#include <radish/game/game.h>

#include <radish/server/interface/codec.h>
#include <radish/server/interface/event.h>
#include <radish/server/interface/request.h>
#include <radish/server/interface/response.h>
#include <radish/server/interface/game_report.h>
#include <radish/server/control/execute.h>
#include <radish/server/control/loader.h>
#include <radish/server/control/message_timing.h>
#include <radish/game/control/start_game.h>
#include <radish/server/control/events/tiles.h>
#include <radish/logging/logging.h>

#include <zucchini/api/api.h>
#include <zucchini/ipc/message.h>

#include <errno.h>
#include <inttypes.h>
#include <stdarg.h>
#include <signal.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

///
/// Der Server ist die Gegenseite des Clients: er haelt den Spielzustand und
/// haengt ueber die Zucchini-Api daran, was von draussen hereinkommt.
///
/// Zucchini nimmt die UDP-Pakete an; dieses Programm ist aus dessen Sicht ein
/// lokaler Client, der ueber zwei Ringpuffer im Shared Memory angebunden ist
/// (siehe zucchini/api/api.h). Es gibt also zwei Prozesse: zucchini_server und
/// diesen hier.
///
///     Browser ──► Backend ──UDP──► zucchini_server ──Ringpuffer──► server
///
/// Der Name unten muss zu dem passen, unter dem die Zucchini-Instanz laeuft --
/// aus ihm leiten beide Seiten die Namen der Ringpuffer und der Wakeup-FIFO ab.
/// Einen Default gibt es nicht, auch zucchini_server verlangt den Namen
/// (-n). Im Container reicht game-instance-entrypoint.sh beiden denselben
/// durch.
///
///     server <zucchini-name>
///
/// Die Welt, mit der das Spiel beginnt, kommt aus der Umgebung:
///
///     RADISH_WORLD_PATH=assets/worlds/default.json server
///
/// Eine Weltdefinition (game/schema/world.schema.json). Ohne sie ist die Welt ein
/// Raster aus Grund in der groessten Form; mit einer, die sich nicht lesen laesst,
/// faengt der Server gar nicht erst an. Sie ist die Standardwelt: bringt ein
/// Spielstart eine eigene mit ("welt", die Karte, die der Host gewaehlt hat),
/// ersetzt die sie beim Einrichten (RAD_StartGame, game/control/start_game.h).
///
/// Wer spielt, legt das Backend beim Start eines Spiels als Datei ab, und der
/// Server erfaehrt davon per Signal:
///
///     RADISH_GAME_START_PATH=/run/radish/game-instance-1/spielstart.json
///     RADISH_GAME_PID_PATH=/run/radish/game-instance-1/radish_server.pid
///
/// Das Django des Game-Servers (radish/game-server/instances/domain/game_files.py) schreibt
/// die Spielstart-Datei (game/schema/spielstart.schema.json) bzw. loescht sie beim
/// Abbruch und schickt danach SIGUSR1 an die PID aus der PID-Datei. Die schreibt
/// dieser Server selbst, und zwar erst, nachdem der Handler fuer SIGUSR1 steht:
/// ohne ihn beendet das Signal den Prozess, und eine PID, die vorher schon in der
/// Datei stuende, liesse genau das zu. Beim Beenden loescht er sie wieder.
///
/// Auf das Signal liest er die Datei neu (game_start_changed): ist sie da, wird
/// sie geladen, fehlt sie, ist kein Spiel mehr angesetzt. Eine Rueckmeldung an
/// Django gibt es nicht -- was ankam, steht nur im Log. Fehlen die beiden
/// Variablen (meist auf dem Host), gibt es weder PID-Datei noch Spielstart.
///
/// Das Ende eines Spiels meldet der Server dem Backend ueber ein Programm, das
/// er dafuer startet (interface/game_report.h):
///
///     RADISH_GAME_FINISHED_COMMAND=/usr/local/bin/register_instance.py
///
/// Fehlt die Variable, wird nicht gemeldet.
///
/// Wohin das Log schreibt und ab welcher Stufe (radish/logging/logging.h):
///
///     RADISH_LOG_PATH=/var/log/radish/game-instance-1.log
///     RADISH_LOG_LEVEL=debug
///
/// Ohne Pfad geht das Log nach stdout -- im Container also ueber supervisord zu
/// docker logs. Ohne Stufe gilt INFO. Als Instanz steht der Zucchini-Name in
/// jeder Zeile.
///
/// Die Umgebungsvariable mit dem Pfad der Weltdefinition (siehe main).
#define RAD_SERVER_WORLD_PATH_VARIABLE "RADISH_WORLD_PATH"

/// Die Umgebungsvariablen mit den Pfaden der Spielstart- und der PID-Datei (oben).
#define RAD_SERVER_GAME_START_PATH_VARIABLE "RADISH_GAME_START_PATH"
#define RAD_SERVER_PID_PATH_VARIABLE "RADISH_GAME_PID_PATH"

/// Die Umgebungsvariablen mit Datei und Stufe des Logs (oben).
#define RAD_SERVER_LOG_PATH_VARIABLE "RADISH_LOG_PATH"
#define RAD_SERVER_LOG_LEVEL_VARIABLE "RADISH_LOG_LEVEL"

/// Unter diesem Namen meldet main ins Log (radish/logging/logging.h, Feld name).
#define RAD_SERVER_LOG_NAME "main"

///
/// Das Programm, das das Ende eines Spiels an das Backend meldet
/// (interface/game_report.h) -- im Container docker/game-server/
/// register_instance.py. Fehlt sie (meist auf dem Host), wird nicht gemeldet.
///
#define RAD_SERVER_GAME_FINISHED_COMMAND_VARIABLE "RADISH_GAME_FINISHED_COMMAND"

///
/// Obergrenze einer Nachricht: ein Ringpuffer-Slot abzueglich des Kopfes, den
/// zucchini selbst davorsetzt (Ziel bzw. Absender, zucchini/ipc/message.h).
/// Kommt aus zucchini, statt hier als Zahl zu stehen -- laenger kann ohnehin
/// nichts ankommen und nichts hinausgehen.
///
#define RAD_SERVER_MESSAGE_SIZE ZUC_MESSAGE_MAX_PAYLOAD

///
/// Wie lange auf die Wakeup-FIFO gewartet wird, bevor die Schleife ohnehin
/// einmal durchlaeuft. Der Ausstieg per Signal wird dadurch spaetestens nach
/// dieser Zeit wirksam.
///
#define RAD_SERVER_WAIT_TIMEOUT_MS 1000

///
/// Wie lange eine Nachricht auf einen freien Platz im Sendepuffer wartet
/// (send_message): so viele Versuche im Abstand von RAD_SERVER_SEND_RETRY_MS.
///
/// Der Puffer hat ZUC_RING_BUFFER_SLOT_COUNT Plaetze, und zucchini_server leert
/// ihn in seiner Schleife, die spaetestens alle 5 ms durchlaeuft. Wer mehr
/// Nachrichten auf einmal schickt als Plaetze frei sind -- eine Discover-Antwort
/// ist eine Nachricht je Feld --, muss also warten und darf nicht verwerfen. Die
/// Grenze ist grosszuegig bemessen, damit sie nur greift, wenn zucchini_server
/// gar nicht mehr abholt: dann soll der Server nicht haengenbleiben.
///
#define RAD_SERVER_SEND_RETRY_MS 1
#define RAD_SERVER_SEND_RETRY_LIMIT 100


///
/// Wird aus dem Signal-Handler gesetzt und in der Schleife gelesen; deshalb
/// volatile sig_atomic_t und nicht bool.
///
static volatile sig_atomic_t terminate = 0;

///
/// Gesetzt von SIGUSR1: die Spielstart-Datei hat sich geaendert. Die Schleife setzt
/// es zurueck, bevor sie liest -- ein Signal waehrend des Lesens fuehrt so zu einem
/// weiteren Durchlauf und geht nicht verloren.
///
static volatile sig_atomic_t game_start_changed = 0;


static void describe_unit_path(const RAD_Path_t *path, char *out, size_t size);
static void send_game_finished(RAD_Control_t control, ZUC_Api_t api, uint64_t target);
static void report_game_finished(RAD_Control_t control, RAD_UserId_t winner, const char *command);

///
/// Was der Zugwechsel braucht (on_turn_changed): die Api, um zu senden, und die
/// Steuerung, um alle Einheiten neu zu schicken. Zeiger auf die Variablen in
/// main und nicht ihre Werte -- abonniert wird, bevor es beide gibt; solange
/// eine NULL ist, geht das Entsprechende nicht hinaus.
///
/// Dazu fuer das Spielende (on_game_finished) das Programm, das es ans Backend
/// meldet, NULL fuer keins (RAD_SERVER_GAME_FINISHED_COMMAND_VARIABLE).
///
typedef struct
{
    const ZUC_Api_t *api;
    const RAD_Control_t *control;
    const char *game_finished_command;
} RAD_ServerTurnTarget_t;

///
/// Wer verbunden ist: je Spieler der Zucchini-Code, unter dem er zu erreichen
/// ist. Mit dem Nebel des Krieges geht nicht mehr alles an alle -- was ein
/// Spieler erfahren darf, sagt das Spiel ueber seine Ereignisse je Spieler
/// (RAD_EventManagerSubscribeToUnitEventsOf), und hierhin schickt der Server es.
///
/// **Eingetragen wird, wer schreibt** (connect_player in dispatch_message), mit
/// jeder Nachricht neu: ein Beitritt ist im Protokoll nicht vorgesehen, und nach
/// einem Neuaufbau der Verbindung kommt derselbe Spieler unter einem neuen Code.
/// Je Eintrag haelt der Event-Manager ein Abo, dessen user_argument der Eintrag
/// selbst ist -- deshalb eine Tabelle fester Adresse und kein Wert auf dem
/// Stapel.
///
/// Mit einem neuen Spiel (RAD_ControlResetGame) entsteht ein neuer Event-Manager
/// ohne Abos, und die Codes vergibt das Backend je Spiel neu: die Tabelle wird
/// geleert (forget_connections), und wer weiterspielt, steht mit seiner naechsten
/// Nachricht wieder darin.
///
#define RAD_SERVER_MAX_CONNECTIONS RAD_EVENT_MAX_RECIPIENTS

typedef struct
{
    /// RAD_USER_NONE fuer einen freien Platz.
    RAD_UserId_t user;
    uint64_t code;
    ZUC_Api_t api;
} RAD_ServerConnection_t;

/// Statisch und damit genullt: RAD_USER_NONE ist 0, jeder Platz ist frei.
static RAD_ServerConnection_t connections[RAD_SERVER_MAX_CONNECTIONS];

static void handle_signal(int signum)
{
    (void)signum;
    terminate = 1;
}

static void handle_game_start_signal(int signum)
{
    (void)signum;
    game_start_changed = 1;
}

///
/// Liefert den Wert der Umgebungsvariable, oder NULL, wenn sie fehlt oder leer ist
/// -- leer zaehlt wie nicht gesetzt, wie bei RADISH_WORLD_PATH.
///
static const char* path_from_environment(const char *variable)
{
    const char *path = getenv(variable);
    if((path != NULL) && (path[0] == '\0'))
    {
        return NULL;
    }
    return path;
}

///
/// Schreibt die eigene PID nach "path", damit Django weiss, wohin SIGUSR1 geht.
/// false, wenn das nicht klappt -- dann erreicht den Server kein Spielstart.
///
static bool write_pid_file(const char *path)
{
    FILE *file = fopen(path, "w");
    if(file == NULL)
    {
        return false;
    }
    const bool written = (fprintf(file, "%ld\n", (long)getpid()) > 0);
    const bool closed = (fclose(file) == 0);
    return written && closed;
}

///
/// Liest die Spielstart-Datei nach dem Signal und richtet das Spiel danach ein:
/// beide Spieler spielen mit, ihre Armeen stehen in ihrer Reserve. Beides macht
/// das Spielmodul (RAD_StartGameFromFile, radish/game/control/start_game.h); hier
/// steht nur, was ins Log geht. Wer danach dran ist, meldet das Spiel selbst
/// (on_turn_changed).
///
/// Vorher setzt die Hauptschleife das Spiel zurueck (RAD_ControlResetGame):
/// ein neuer Start trifft immer auf ein leeres Spiel, gleich was vorher war --
/// ein beendetes, ein abgebrochenes oder eines, dem nach dem Ende noch jemand
/// mit einem Kommando beigetreten ist. Das Ende eines Spiels und ein Abbruch im
/// Backend (die Datei ist weg) setzen dagegen nichts zurueck: das alte Spiel
/// bleibt mit Sieger und Punkten stehen, bis das naechste kommt.
///
/// Ist die Datei ungueltig, bleibt es beim leeren Spiel -- das Backend wollte
/// ein neues, das alte gilt nicht mehr --, und das Log sagt, warum.
///
static void load_game_start(RAD_Control_t control, const char *path)
{
    RAD_GameResult_t game_result = RAD_GAME_OK;
    const RAD_GameStartResult_t result = RAD_ControlStartGameFromFile(control, path, &game_result);
    if(result == RAD_GAME_START_ERROR_REJECTED)
    {
        RAD_LogWarning(RAD_SERVER_LOG_NAME, "Spielstart: nicht eingerichtet -- %s.", RAD_GameResultText(game_result));
        return;
    }
    if(result != RAD_GAME_START_OK)
    {
        RAD_LogWarning(RAD_SERVER_LOG_NAME, "Spielstart: %s nicht geladen -- %s.", path, RAD_GameStartResultText(result));
        return;
    }

    // Was daraus wurde, aus dem Spiel gelesen und nicht aus der Datei: so steht im
    // Log, was wirklich eingerichtet ist -- auch, ob die Karte des Starts gilt.
    RAD_LogInfo(RAD_SERVER_LOG_NAME, "Spielstart eingerichtet, Welt %" PRId32 " x %" PRId32 " Felder, %" PRId32 " Mitspieler.",
                RAD_ControlWorldWidth(control), RAD_ControlWorldHeight(control),
                RAD_ControlNumberOfPlayers(control));
    for(int32_t i=0;i < RAD_ControlNumberOfPlayers(control); ++i)
    {
        const RAD_UserId_t user = RAD_ControlPlayerAt(control, i);
        char identifier[RAD_GAME_START_IDENTIFIER_LENGTH + 1];
        RAD_IdentifierFromUserId(user, identifier);
        RAD_LogInfo(RAD_SERVER_LOG_NAME, "Spielstart: %s (Id 0x%" PRIx64 ") mit %" PRId32 " Einheiten in der Reserve.",
                    identifier,
                    user,
                    RAD_ControlNumberOfUserUnits(control, user));
    }
}

///
/// Haengt Text wie printf an "out" an, ohne ueber "size" hinauszuschreiben: was
/// nicht mehr passt, faellt weg. Fuer Logzeilen, die aus Teilen entstehen -- eine
/// Zeile soll mit einem einzigen Aufruf ins Log (radish/logging/logging.h).
///
__attribute__((format(printf, 3, 4)))
static void append_text(char *out, size_t size, const char *format, ...)
{
    const size_t used = strlen(out);
    if(used + 1 >= size)
    {
        return;
    }
    va_list arguments;
    va_start(arguments, format);
    vsnprintf(out + used, size - used, format, arguments);
    va_end(arguments);
}

///
/// Beschreibt ein gelesenes Kommando fuer das Log: seine Art und deren Felder,
/// nach "out" (wird ueberschrieben). Die Namen stehen hier und nicht im Codec:
/// dort gibt es Wire-Nummern, weil die auf die Strecke gehen -- ein Name zum Lesen
/// ist etwas anderes und wird ausser hier von niemandem gebraucht.
///
static void describe_command(const RAD_Command_t *command, char *out, size_t size)
{
    out[0] = '\0';
    switch(command->header.type)
    {
        case RAD_COMMAND_TYPE_DEPLOY_UNIT:
            append_text(out, size, "deploy_unit   id=%d auf (%d,%d)",
                        command->command.deploy_unit.unit,
                        command->command.deploy_unit.x,
                        command->command.deploy_unit.y);
            break;

        // Der Weg und nicht sein Ziel: wo die Figur aufsetzt, steht erst am Ende --
        // was dazwischen liegt, entscheidet, ob der Zug ueberhaupt so geht.
        case RAD_COMMAND_TYPE_MOVE_UNIT:
            append_text(out, size, "move_entity   id=%d ", command->command.move_unit.unit);
            describe_unit_path(&command->command.move_unit.path, out, size);
            break;

        case RAD_COMMAND_TYPE_REMOVE_UNIT:
            append_text(out, size, "remove_entity id=%d", command->command.remove_unit.unit);
            break;

        case RAD_COMMAND_TYPE_CREATE_TILE:
            append_text(out, size, "create_tile   typ=%d auf (%d,%d) z=%d",
                        (int)command->command.create_tile.tile_type,
                        command->command.create_tile.x,
                        command->command.create_tile.y,
                        command->command.create_tile.z);
            break;

        case RAD_COMMAND_TYPE_REMOVE_TILE:
            append_text(out, size, "remove_tile   auf (%d,%d)",
                        command->command.remove_tile.x,
                        command->command.remove_tile.y);
            break;

        // Ohne Nutzlast: was zu sagen war, steht schon im Kopf.
        case RAD_COMMAND_TYPE_END_TURN:
            append_text(out, size, "end_turn");
            break;

        case RAD_COMMAND_TYPE_ATTACK:
            append_text(out, size, "attack        id=%d auf (%d,%d)",
                        command->command.attack.unit,
                        command->command.attack.x,
                        command->command.attack.y);
            break;

        case RAD_COMMAND_TYPE_USE:
            append_text(out, size, "use           id=%d auf (%d,%d)",
                        command->command.use.unit,
                        command->command.use.x,
                        command->command.use.y);
            break;

        // Unerreichbar: ein Kommando ohne Art kommt aus dem Codec nicht heraus.
        case RAD_COMMAND_TYPE_NONE:
        default:
            append_text(out, size, "ohne Art");
            break;
    }
}

///
/// Schreibt ein gelesenes Kommando ins Log, eine Zeile auf DEBUG: Sequenznummer
/// und Absender zusammen -- die Nummer allein benennt kein Kommando, sie zaehlt je
/// Benutzer (siehe command.h) --, dann die Art mit ihren Feldern.
///
static void log_command(const RAD_Command_t *command)
{
    char description[RAD_LOG_LINE_LENGTH];
    describe_command(command, description, sizeof(description));
    RAD_LogDebug(RAD_SERVER_LOG_NAME, "<- #%" PRIu64 " von 0x%" PRIx64 " %s",
                 command->header.sequence,
                 command->header.user,
                 description);
}

///
/// Haengt die Felder eines Weges an "out" an, in ihrer Reihenfolge.
///
/// Ein eigener Helfer, weil ein Pfad eine Schleife braucht und ein Format keine
/// hat. Die Felder stehen absolut da, so wie im Kommando (model/path/path.h), und
/// das erste ist das, auf dem die Figur schon steht -- deshalb "von" und dann der
/// Rest.
///
/// **Geloggt werden Schritte, gezaehlt sind Felder.** number_of_steps zaehlt seit
/// dem Startfeld Felder; ein Weg aus n Feldern ist n-1 Schritte weit. Hier steht
/// die Zahl, die jemand nachzaehlen wuerde, wenn er auf die Klammern sieht.
///
/// Nur die belegten Plaetze. Hinter number_of_steps fahren die ungenutzten mit und
/// stehen genullt (move_unit.h); sie mitzuloggen hiesse, sechzehnmal (0,0) in die
/// Zeile zu schreiben, wo drei Schritte gemeint sind.
///
/// Ein Pfad mit weniger als zwei Feldern kommt aus dem Codec nicht heraus. Er wird
/// hier trotzdem abgefangen, weil die Zeile sonst "von" ohne ein Feld dahinter
/// schriebe -- und ein Log soll auch dann lesbar bleiben, wenn die Annahme faellt.
///
static void describe_unit_path(const RAD_Path_t *path, char *out, size_t size)
{
    if(path->number_of_steps < 2)
    {
        append_text(out, size, "ohne Weg (%d Feld%s)",
                    (int)path->number_of_steps,
                    (path->number_of_steps == 1) ? "" : "er");
        return;
    }

    const int32_t steps = (int32_t)path->number_of_steps - 1;

    append_text(out, size, "von (%d,%d) in %d Schritt%s nach",
                (int)path->steps_to[0].x, (int)path->steps_to[0].y,
                steps,
                (steps == 1) ? "" : "en");

    for(int32_t i = 1; i < (int32_t)path->number_of_steps; ++i)
    {
        append_text(out, size, " (%d,%d)", (int)path->steps_to[i].x, (int)path->steps_to[i].y);
    }
}

///
/// Legt eine Nachricht in den Sendepuffer und wartet, solange er voll ist
/// (RAD_SERVER_SEND_RETRY_LIMIT). false erst, wenn er auch danach voll ist --
/// oder die Nachricht fuer einen Slot zu gross ist, was kein Warten behebt;
/// ZUC_ApiSendTo unterscheidet beides nicht, deshalb wird die Groesse vorher
/// geprueft.
///
/// "target" ist der Zucchini-Code des Empfaengers, ZUC_MESSAGE_BROADCAST fuer
/// jeden Client. **An einen geht, was nur der Anfragende braucht** -- die Antwort
/// auf sein Kommando oder seine Discover-Anfrage; der Code ist der, den
/// ZUC_ApiReceive als Absender geliefert hat. **An einen Spieler geht, was nur er
/// sehen darf** -- die Ereignisse der Einheiten und ihr neuer Stand, unter dem
/// Code aus "connections". **An alle geht, was alle wissen** -- der Zugwechsel,
/// die Runde, das Ende. Ob ein Code noch
/// erreichbar ist, weiss erst zucchini_server; eine Nachricht an einen
/// unbekannten verwirft es mit einer Zeile im eigenen Log, hier gilt sie als
/// abgeschickt.
///
static bool send_message(ZUC_Api_t api, uint64_t target, const uint8_t *message, uint16_t message_size)
{
    if(message_size > RAD_SERVER_MESSAGE_SIZE)
    {
        return false;
    }

    const struct timespec pause = {
        .tv_sec = 0,
        .tv_nsec = RAD_SERVER_SEND_RETRY_MS * 1000L * 1000L
    };

    for(int32_t attempt = 0; attempt <= RAD_SERVER_SEND_RETRY_LIMIT; ++attempt)
    {
        if(0 == ZUC_ApiSendTo(api, target, message, message_size))
        {
            return true;
        }
        nanosleep(&pause, NULL);
    }

    return false;
}

///
/// Schickt eine fertig gepackte Nachricht ab und loggt, was es war. "label" ist
/// nur fuers Log. Geht beim Packen etwas schief, steht der Grund im Log, und es
/// geht nichts hinaus.
///
static void send_packed(ZUC_Api_t api, uint64_t target, RAD_NetCodecResult_t result,
                        const uint8_t *message, uint16_t message_size, const char *label)
{
    if(result != RAD_NET_CODEC_OK)
    {
        RAD_LogWarning(RAD_SERVER_LOG_NAME, "-> %s nicht gepackt: %s", label, RAD_NetCodecResultText(result));
        return;
    }

    if(!send_message(api, target, message, message_size))
    {
        RAD_LogWarning(RAD_SERVER_LOG_NAME, "-> %s nicht abgeschickt -- Ringpuffer voll?", label);
        return;
    }

    // Nur ob an alle oder an einen, nicht an wen: der Code ist das Geheimnis, mit
    // dem das Backend Nachrichten durch zucchini_server bringt (message.h), und
    // gehoert nicht ins Log.
    RAD_LogDebug(RAD_SERVER_LOG_NAME, "-> %s%s, %u Bytes", label, (target == ZUC_MESSAGE_BROADCAST) ? "" : " (an einen)", message_size);
}

///
/// Die Felder des angefragten Ausschnitts, eine Nachricht je Feld
/// (NetTilesEvent mit einem Eintrag).
///
/// **Eine je Feld, nicht eine je Zeile oder fuer alle.** Wie viele Felder in
/// einen Slot passen, haengt an der Groesse eines Feldes auf der Strecke und an
/// der Breite der Welt -- beides aendert sich. Ein Feld je Nachricht passt, solange
/// ein einzelnes Feld passt, und das Warten bei vollem Puffer uebernimmt
/// send_message.
///
/// **Bleibt der Puffer voll, endet die Antwort.** send_message hat dann schon
/// RAD_SERVER_SEND_RETRY_LIMIT Versuche lang gewartet, und zucchini_server holt
/// offenbar nichts mehr ab. Jedes weitere Feld wartete genauso lange und kaeme
/// genauso wenig an -- bei einer ganzen Welt stuende der Server sekundenlang.
/// Die uebrigen Felder zaehlen als nicht verschickt.
///
/// Der Ausschnitt wird auf die Welt zugeschnitten: was ausserhalb liegt, gibt es
/// nicht und kommt nicht mit, ein Ausschnitt ganz ausserhalb ergibt keine Felder.
/// Gerechnet wird in 64 Bit, weil x + w in uint32 ueberlaufen kann -- ein
/// Ausschnitt ist, was ein Client geschickt hat. Die Felder selbst liest
/// RAD_ControlTileAt, das die Grenzen noch einmal prueft.
///
static void send_discover_tiles(RAD_Control_t control, ZUC_Api_t api, uint64_t target, RAD_UserId_t user,
                                const RAD_DiscoverRequest_t *request)
{
    const uint64_t width = (uint64_t)RAD_ControlWorldWidth(control);
    const uint64_t height = (uint64_t)RAD_ControlWorldHeight(control);

    const uint64_t x_begin = (request->x < width) ? request->x : width;
    const uint64_t y_begin = (request->y < height) ? request->y : height;
    const uint64_t x_end_requested = (uint64_t)request->x + (uint64_t)request->w;
    const uint64_t y_end_requested = (uint64_t)request->y + (uint64_t)request->h;
    const uint64_t x_end = (x_end_requested < width) ? x_end_requested : width;
    const uint64_t y_end = (y_end_requested < height) ? y_end_requested : height;

    uint8_t message[RAD_SERVER_MESSAGE_SIZE];
    uint16_t message_size = 0;
    int32_t sent = 0;
    int32_t failed = 0;
    bool stalled = false;

    for(uint64_t y = y_begin; (y < y_end) && !stalled; ++y)
    {
        for(uint64_t x = x_begin; (x < x_end) && !stalled; ++x)
        {
            RAD_Tile_t tile;
            // Wie "user" es kennen darf: eine Einheit, die er nicht sieht, steht
            // nicht darin (RAD_ControlTileAtFor) -- das Gelaende sieht jeder.
            if(!RAD_ControlTileAtFor(control, user, (int32_t)x, (int32_t)y, &tile))
            {
                failed++;
                continue;
            }

            const RAD_NetCodecResult_t result =
                RAD_SerializeTilesEventToMessage(&tile, 1, message, (uint16_t)sizeof(message), &message_size);
            if(result != RAD_NET_CODEC_OK)
            {
                RAD_LogWarning(RAD_SERVER_LOG_NAME, "-> Feld (%" PRIu64 ",%" PRIu64 ") nicht gepackt: %s", x, y, RAD_NetCodecResultText(result));
                failed++;
                continue;
            }

            if(!send_message(api, target, message, message_size))
            {
                RAD_LogWarning(RAD_SERVER_LOG_NAME, "-> Feld (%" PRIu64 ",%" PRIu64 ") nicht abgeschickt -- Ringpuffer voll, Rest der Antwort entfaellt", x, y);
                stalled = true;
                continue;
            }

            sent++;
        }
    }

    // Was nach dem Abbruch nicht mehr versucht wurde, zaehlt mit -- das Feld, an
    // dem es scheiterte, eingeschlossen.
    if(stalled)
    {
        failed = (int32_t)((x_end - x_begin) * (y_end - y_begin)) - sent;
    }

    // Eine Zeile fuer alle Felder statt einer je Nachricht: bei einer ganzen Welt
    // waeren es sonst so viele Zeilen wie Felder.
    char not_sent[48] = "";
    if(failed > 0)
    {
        snprintf(not_sent, sizeof(not_sent), ", %d nicht verschickt", failed);
    }
    RAD_LogDebug(RAD_SERVER_LOG_NAME, "-> tiles, %d Felder (x %" PRIu64 "..%" PRIu64 ", y %" PRIu64 "..%" PRIu64 ")%s",
                 sent, x_begin, x_end, y_begin, y_end, not_sent);
}

///
/// Wer gerade dran ist (NetCurrentPlayerEvent), an den Anfragenden -- als Teil
/// der Antwort auf eine Discover-Anfrage. Ein Zugwechsel geht ueber
/// on_turn_changed an alle hinaus.
///
static void send_current_player(RAD_Control_t control, ZUC_Api_t api, uint64_t target)
{
    uint8_t message[RAD_SERVER_MESSAGE_SIZE];
    uint16_t message_size = 0;

    const RAD_UserId_t current = RAD_ControlCurrentUser(control);
    const RAD_NetCodecResult_t result =
        RAD_SerializeCurrentPlayerEventToMessage(current, message, (uint16_t)sizeof(message), &message_size);
    send_packed(api, target, result, message, message_size, "current_player");
}

///
/// Die laufende Runde und nach wie vielen gewertet wird -- mit jedem Zugwechsel
/// an alle und auf eine Discover-Anfrage an den Anfragenden.
///
static void send_round(RAD_Control_t control, ZUC_Api_t api, uint64_t target)
{
    uint8_t message[RAD_SERVER_MESSAGE_SIZE];
    uint16_t message_size = 0;

    const RAD_NetCodecResult_t result =
        RAD_SerializeRoundEventToMessage((uint32_t)RAD_ControlRound(control),
                                         (uint32_t)RAD_ControlNumberOfRounds(control),
                                         message, (uint16_t)sizeof(message), &message_size);
    send_packed(api, target, result, message, message_size, "round");
}

///
/// Die Antwort auf eine Discover-Anfrage, je eine Nachricht: wer dran ist, die
/// Runde, wie das Spiel ausgegangen ist (nur, wenn es vorbei ist), wer
/// mitspielt, wie gross die Welt ist, wo jeder Mitspieler aufstellen darf -- und
/// danach die Felder des angefragten
/// Ausschnitts (send_discover_tiles). Die Groesse kommt vor den Feldern, damit ein
/// Client sie einordnen kann.
///
/// Sie gehen nur an den, der gefragt hat ("target"): es sind Zustaende, keine
/// Aenderungen, und jeder Client fragt sie selbst an, sobald er verbunden ist.
/// Bei einer ganzen Welt ist das eine Nachricht je Feld -- an alle verschickt,
/// liefe jeder Beitritt einmal durch jeden Client.
///
static void send_discover_events(RAD_Control_t control, ZUC_Api_t api, uint64_t target, RAD_UserId_t user,
                                 const RAD_DiscoverRequest_t *request)
{
    uint8_t message[RAD_SERVER_MESSAGE_SIZE];
    uint16_t message_size = 0;
    RAD_NetCodecResult_t result;

    send_current_player(control, api, target);
    send_round(control, api, target);

    // Ist es schon vorbei, steht das gleich hinter der Runde -- dieselbe
    // Nachricht wie beim Ende selbst (on_game_finished).
    if(RAD_ControlIsFinished(control))
    {
        send_game_finished(control, api, target);
    }

    // Ohne feste Obergrenze von hier aus: wie viele mitspielen koennen, steht
    // privat im Spiel. Mindestens ein Platz, weil ein Array der Laenge null
    // kein gueltiges C ist -- mitgeschickt werden nur "number_of_players".
    const int32_t number_of_players = RAD_ControlNumberOfPlayers(control);
    RAD_UserId_t players[(number_of_players > 0) ? number_of_players : 1];
    for(int32_t i = 0; i < number_of_players; ++i)
    {
        players[i] = RAD_ControlPlayerAt(control, i);
    }
    result = RAD_SerializePlayersEventToMessage(players, (size_t)number_of_players,
                                                message, (uint16_t)sizeof(message), &message_size);
    send_packed(api, target, result, message, message_size, "players");

    result = RAD_SerializeWorldSizeEventToMessage((uint32_t)RAD_ControlWorldWidth(control),
                                                  (uint32_t)RAD_ControlWorldHeight(control),
                                                  message, (uint16_t)sizeof(message), &message_size);
    send_packed(api, target, result, message, message_size, "world_size");

    // Nach der Groesse: die Zone an der Ostkante haengt an der Breite.
    for(int32_t i = 0; i < number_of_players; ++i)
    {
        int32_t min_x = 0, min_y = 0, max_x = 0, max_y = 0;
        if(!RAD_ControlDeployZone(control, players[i], &min_x, &min_y, &max_x, &max_y))
        {
            continue;
        }
        result = RAD_SerializeDeployZoneEventToMessage(players[i],
                                                       (uint32_t)min_x, (uint32_t)min_y,
                                                       (uint32_t)max_x, (uint32_t)max_y,
                                                       message, (uint16_t)sizeof(message), &message_size);
        send_packed(api, target, result, message, message_size, "deploy_zone");
    }

    send_discover_tiles(control, api, target, user, request);
}

///
/// Die Antwort auf eine Reserve-Anfrage, an den Anfragenden: jede Einheit, die
/// noch in der Reserve steht, als eigene Nachricht, in der Reihenfolge ihrer Ids
/// -- beide Spieler, der Client zeigt auch die fremde Reserve
/// (protobuf/discover.proto). Steht keine in der Reserve, geht nichts hinaus.
///
static void send_reserve_units(RAD_Control_t control, ZUC_Api_t api, uint64_t target)
{
    uint8_t message[RAD_SERVER_MESSAGE_SIZE];
    int32_t sent = 0;

    for(int32_t i = 0; i < RAD_ControlNumberOfUnits(control); ++i)
    {
        RAD_Unit_t unit;
        if(!RAD_ControlUnitAt(control, i, &unit) || (unit.state != RAD_UNIT_STATE_RESERVE))
        {
            continue;
        }

        uint16_t message_size = 0;
        const RAD_NetCodecResult_t result =
            RAD_SerializeReserveUnitEventToMessage(&unit, message, (uint16_t)sizeof(message), &message_size);
        send_packed(api, target, result, message, message_size, "reserve_unit");
        sent++;
    }

    RAD_LogDebug(RAD_SERVER_LOG_NAME, "-> Reserve: %" PRId32 " Einheiten", sent);
}

///
/// Jede Einheit, die einem Spieler gehoert und die "user" kennen darf, als
/// eigene Nachricht an "target", in der Reihenfolge ihrer Ids: seine eigenen,
/// gleich ob in der Reserve oder auf dem Feld, und fremde auf dem Feld in seiner
/// Sicht (RAD_ControlUnitAtFor). Als Antwort auf eine Einheiten-Anfrage an den
/// Anfragenden, nach einem Zugwechsel an jeden verbundenen Spieler
/// (on_turn_changed).
///
static void send_units(RAD_Control_t control, ZUC_Api_t api, uint64_t target, RAD_UserId_t user)
{
    uint8_t message[RAD_SERVER_MESSAGE_SIZE];
    int32_t sent = 0;

    for(int32_t i = 0; i < RAD_ControlNumberOfUnits(control); ++i)
    {
        RAD_Unit_t unit;
        // Nur, was "user" kennen darf: seine eigenen, und fremde in seiner Sicht.
        if(!RAD_ControlUnitAtFor(control, user, i, &unit) || (unit.owner == RAD_USER_NONE))
        {
            continue;
        }

        uint16_t message_size = 0;
        const RAD_NetCodecResult_t result =
            RAD_SerializeUnitEventToMessage(&unit, message, (uint16_t)sizeof(message), &message_size);
        send_packed(api, target, result, message, message_size, "unit");
        sent++;
    }

    RAD_LogDebug(RAD_SERVER_LOG_NAME, "-> Einheiten: %" PRId32, sent);
}

///
/// Eine einzelne Einheit mit ihrem jetzigen Stand (NetUnitEvent) an jeden
/// verbundenen Spieler, der sie kennen darf -- ihren Besitzer und wer ihr Feld
/// sieht (RAD_ControlUnitAtFor). Nach einem Zug oder Angriff, damit sie sehen,
/// was sie in diesem Zug schon getan hat (NetUnit.moved, attacked). Gibt es sie
/// nicht, geht nichts hinaus.
///
static void send_unit(RAD_Control_t control, ZUC_Api_t api, RAD_UnitId_t id)
{
    for(int32_t i = 0; i < RAD_ControlNumberOfUnits(control); ++i)
    {
        RAD_Unit_t unit;
        if(!RAD_ControlUnitAt(control, i, &unit) || (unit.id != id))
        {
            continue;
        }

        // An jeden, der sie kennen darf -- den Besitzer und wer sie sieht.
        for(int32_t c = 0; c < RAD_SERVER_MAX_CONNECTIONS; ++c)
        {
            const RAD_ServerConnection_t *connection = &connections[c];
            if((connection->user == RAD_USER_NONE)
               || !RAD_ControlUnitAtFor(control, connection->user, i, &unit))
            {
                continue;
            }

            uint8_t message[RAD_SERVER_MESSAGE_SIZE];
            uint16_t message_size = 0;
            const RAD_NetCodecResult_t result =
                RAD_SerializeUnitEventToMessage(&unit, message, (uint16_t)sizeof(message), &message_size);
            send_packed(api, connection->code, result, message, message_size, "unit");
        }
        return;
    }
}

///
/// Die Einheit, die auf (x, y) steht, mit ihrem jetzigen Stand an jeden, der sie
/// kennen darf (send_unit) -- nach einem Angriff fuer die getroffene, damit sie
/// sehen, was ihr an Mitgliedern und Lebenspunkten bleibt. Steht dort keine
/// (mehr), geht nichts hinaus: eine zerstoerte hat das Spiel schon gemeldet.
///
static void send_unit_at(RAD_Control_t control, ZUC_Api_t api, int32_t x, int32_t y)
{
    for(int32_t i = 0; i < RAD_ControlNumberOfUnits(control); ++i)
    {
        RAD_Unit_t unit;
        if(RAD_ControlUnitAt(control, i, &unit) && (unit.state == RAD_UNIT_STATE_DEPLOYED)
           && (unit.x == x) && (unit.y == y))
        {
            send_unit(control, api, unit.id);
            return;
        }
    }
}

///
/// Die Einheiten-Ereignisse des Spiels, zweimal abonniert
/// (RAD_EventsUnitChangedCallback_t, event_manager.h):
///
///   ohne Empfaenger   log_unit_*: jedes Ereignis genau einmal, ungefiltert --
///                     nur ins Log, denn es zeigt, was kein Spieler sehen darf
///   je Spieler        player_unit_*: was das Spiel diesem Spieler meldet, an
///                     seinen Code; "user_argument" ist sein Eintrag in
///                     "connections" (connect_player)
///
/// Gemeldet wird synchron aus RAD_ControlExecuteCommand heraus: ein Ereignis geht
/// also vor der Antwort auf das Kommando hinaus.
///

static void log_unit_deployed(void *user_argument, const RAD_Unit_t *unit, int32_t x, int32_t y)
{
    (void)user_argument;
    RAD_LogDebug(RAD_SERVER_LOG_NAME, "Einheit %d steht auf (%d,%d)", (int)unit->id, (int)x, (int)y);
}

static void log_unit_destroyed(void *user_argument, const RAD_Unit_t *unit, int32_t x, int32_t y)
{
    (void)user_argument;
    RAD_LogDebug(RAD_SERVER_LOG_NAME, "Einheit %d auf (%d,%d) zerstoert", (int)unit->id, (int)x, (int)y);
}

static void log_unit_moved(void *user_argument, const RAD_Unit_t *unit, const RAD_Path_t *path, int32_t result)
{
    (void)user_argument;
    if((unit == NULL) || (path == NULL) || (path->number_of_steps < 2))
    {
        RAD_LogDebug(RAD_SERVER_LOG_NAME, "Zug ohne Bewegung (%d)", (int)result);
        return;
    }
    RAD_LogDebug(RAD_SERVER_LOG_NAME, "Einheit %d gezogen, %d Felder", (int)unit->id, (int)path->number_of_steps);
}

static void log_unit_attacked(void *user_argument, const RAD_AttackResult_t *result)
{
    (void)user_argument;
    RAD_LogDebug(RAD_SERVER_LOG_NAME, "Einheit %d greift (%d,%d) an: %d Schuesse, %d Treffer, %d durch, %d Schaden, %d gefallen%s",
                 (int)result->attacker, (int)result->x, (int)result->y,
                 (int)result->shots, (int)result->hits, (int)result->penetrations,
                 (int)result->wounds, (int)result->members_killed,
                 result->target_destroyed ? ", Ziel zerstoert" : "");
    for(int32_t i = 0; (i < result->number_of_weapons) && (i < RAD_ATTACK_MAX_WEAPONS); ++i)
    {
        const RAD_AttackWeaponResult_t *counts = &result->weapons[i];
        // Eine Zeile je Waffe, jede mit Angreifer und Ziel: sie steht fuer sich.
        RAD_LogDebug(RAD_SERVER_LOG_NAME, "Einheit %d greift (%d,%d) an, Mitglied %d, Waffe %d: %d Schuesse, %d Treffer, %d durch, %d Schaden, %d gefallen",
                     (int)result->attacker, (int)result->x, (int)result->y,
                     (int)counts->member, (int)counts->weapon,
                     (int)counts->shots, (int)counts->hits, (int)counts->penetrations,
                     (int)counts->wounds, (int)counts->members_killed);
    }
}

static void log_unit_sighted(void *user_argument, const RAD_Unit_t *unit, int32_t x, int32_t y)
{
    (void)user_argument;
    RAD_LogDebug(RAD_SERVER_LOG_NAME, "Einheit %d auf (%d,%d) kommt in Sicht", (int)unit->id, (int)x, (int)y);
}

static void log_unit_lost(void *user_argument, RAD_UnitId_t unit, int32_t x, int32_t y)
{
    (void)user_argument;
    RAD_LogDebug(RAD_SERVER_LOG_NAME, "Einheit %d, zuletzt auf (%d,%d), aus der Sicht", (int)unit, (int)x, (int)y);
}

///
/// Packt mit "serialize" und schickt an den Spieler hinter "user_argument" --
/// das gemeinsame Ende der player_unit_*. Ohne Api geht nichts hinaus.
///
static void send_to_player(void *user_argument, RAD_NetCodecResult_t result,
                           const uint8_t *message, uint16_t message_size, const char *label)
{
    const RAD_ServerConnection_t *connection = (const RAD_ServerConnection_t *)user_argument;
    if((connection->api == NULL) || (connection->user == RAD_USER_NONE))
    {
        return;
    }
    send_packed(connection->api, connection->code, result, message, message_size, label);
}

/// Eine Einheit steht auf dem Feld, aufgestellt oder angelegt: NetUnitDeployedEvent.
static void player_unit_deployed(void *user_argument, const RAD_Unit_t *unit, int32_t x, int32_t y)
{
    uint8_t message[RAD_SERVER_MESSAGE_SIZE];
    uint16_t message_size = 0;
    const RAD_NetCodecResult_t result =
        RAD_SerializeUnitDeployedEventToMessage(unit, x, y, message, (uint16_t)sizeof(message), &message_size);
    send_to_player(user_argument, result, message, message_size, "unit_deployed");
}

///
/// Eine Einheit ist zerstoert und vom Feld: NetUnitDestroyedEvent. Im Kampf
/// geschieht das mitten im Angriff, also vor dessen Meldung.
///
static void player_unit_destroyed(void *user_argument, const RAD_Unit_t *unit, int32_t x, int32_t y)
{
    uint8_t message[RAD_SERVER_MESSAGE_SIZE];
    uint16_t message_size = 0;
    const RAD_NetCodecResult_t result =
        RAD_SerializeUnitDestroyedEventToMessage(unit->id, x, y, message, (uint16_t)sizeof(message), &message_size);
    send_to_player(user_argument, result, message, message_size, "unit_destroyed");
}

///
/// Ein Zug: der Weg, den dieser Spieler davon sah -- der Besitzer den ganzen,
/// ein anderer, was in seiner Sicht lag (NetUnitMovedEvent). Ein Zug, der nicht
/// losging, kommt mit leerem Weg und geht nicht hinaus.
///
static void player_unit_moved(void *user_argument, const RAD_Unit_t *unit, const RAD_Path_t *path, int32_t result)
{
    (void)result;
    if((unit == NULL) || (path == NULL) || (path->number_of_steps < 2))
    {
        return;
    }

    uint8_t message[RAD_SERVER_MESSAGE_SIZE];
    uint16_t message_size = 0;
    const RAD_NetCodecResult_t packed =
        RAD_SerializeUnitMovedEventToMessage(unit->id, path, message, (uint16_t)sizeof(message), &message_size);
    send_to_player(user_argument, packed, message, message_size, "unit_moved");
}

///
/// Ein Angriff: wer, wohin und was er bewirkt hat (NetUnitAttackedEvent) -- ohne
/// Schuetzen, wenn dieser Spieler ihn nicht sieht.
///
static void player_unit_attacked(void *user_argument, const RAD_AttackResult_t *result)
{
    uint8_t message[RAD_SERVER_MESSAGE_SIZE];
    uint16_t message_size = 0;
    const RAD_NetCodecResult_t packed =
        RAD_SerializeUnitAttackedEventToMessage(result, message, (uint16_t)sizeof(message), &message_size);
    send_to_player(user_argument, packed, message, message_size, "unit_attacked");
}

/// Eine fremde Einheit kommt diesem Spieler in die Sicht: NetUnitSightedEvent.
static void player_unit_sighted(void *user_argument, const RAD_Unit_t *unit, int32_t x, int32_t y)
{
    uint8_t message[RAD_SERVER_MESSAGE_SIZE];
    uint16_t message_size = 0;
    const RAD_NetCodecResult_t result =
        RAD_SerializeUnitSightedEventToMessage(unit, x, y, message, (uint16_t)sizeof(message), &message_size);
    send_to_player(user_argument, result, message, message_size, "unit_sighted");
}

/// Eine fremde Einheit verschwindet aus seiner Sicht: NetUnitLostEvent.
static void player_unit_lost(void *user_argument, RAD_UnitId_t unit, int32_t x, int32_t y)
{
    uint8_t message[RAD_SERVER_MESSAGE_SIZE];
    uint16_t message_size = 0;
    const RAD_NetCodecResult_t result =
        RAD_SerializeUnitLostEventToMessage(unit, x, y, message, (uint16_t)sizeof(message), &message_size);
    send_to_player(user_argument, result, message, message_size, "unit_lost");
}

///
/// Traegt "user" mit "code" in die Verbindungen ein (siehe "connections" oben)
/// und abonniert beim ersten Mal seine Ereignisse am Event-Manager des Spiels.
/// Steht er schon darin, wird nur der Code fortgeschrieben. Ist die Tabelle
/// voll oder "user" RAD_USER_NONE, bleibt er draussen und bekommt keine
/// Ereignisse -- im Log steht es.
///
static void connect_player(RAD_EventManager_t *events, ZUC_Api_t api, RAD_UserId_t user, uint64_t code)
{
    if(user == RAD_USER_NONE)
    {
        return;
    }

    RAD_ServerConnection_t *free_slot = NULL;
    for(int32_t i = 0; i < RAD_SERVER_MAX_CONNECTIONS; ++i)
    {
        if(connections[i].user == user)
        {
            connections[i].code = code;
            connections[i].api = api;
            return;
        }
        if((free_slot == NULL) && (connections[i].user == RAD_USER_NONE))
        {
            free_slot = &connections[i];
        }
    }

    if(free_slot == NULL)
    {
        RAD_LogWarning(RAD_SERVER_LOG_NAME, "Spieler 0x%" PRIx64 " nicht verbunden -- schon %d Spieler", user, RAD_SERVER_MAX_CONNECTIONS);
        return;
    }

    *free_slot = (RAD_ServerConnection_t){ .user = user, .code = code, .api = api };
    if(!RAD_EventManagerSubscribeToUnitEventsOf(events, user, (RAD_EventsUnitChangedCallback_t){
        .user_argument = free_slot,
        .spawned = player_unit_deployed,
        .destroyed = player_unit_destroyed,
        .moved = player_unit_moved,
        .attacked = player_unit_attacked,
        .sighted = player_unit_sighted,
        .lost = player_unit_lost
    }))
    {
        RAD_LogWarning(RAD_SERVER_LOG_NAME, "Spieler 0x%" PRIx64 " nicht verbunden -- Ereignisse nicht abonniert", user);
        *free_slot = (RAD_ServerConnection_t){ .user = RAD_USER_NONE };
        return;
    }
    RAD_LogInfo(RAD_SERVER_LOG_NAME, "Spieler 0x%" PRIx64 " verbunden", user);
}

///
/// Leert die Verbindungen -- mit einem neuen Spiel, dessen Event-Manager keine
/// Abos mehr kennt (siehe "connections" oben).
///
static void forget_connections(void)
{
    for(int32_t i = 0; i < RAD_SERVER_MAX_CONNECTIONS; ++i)
    {
        connections[i] = (RAD_ServerConnection_t){ .user = RAD_USER_NONE };
    }
}

///
/// Der Zugwechsel des Spiels (RAD_OnTurnChanged_t): wer jetzt dran ist, an jeden
/// Client, und danach je Spieler die Einheiten neu, die er kennen darf (send_units) -- mit dem Zug hat das
/// Spiel vergessen, was sie getan haben (NetUnit.deployed, moved, attacked).
/// "user_argument" ist ein RAD_ServerTurnTarget_t; solange die Api NULL ist,
/// geht nichts hinaus, solange die Steuerung NULL ist, keine Einheiten.
///
/// Gemeldet wird synchron aus dem Spiel heraus -- beim Abgeben, beim Beitritt
/// mit dem ersten Kommando und beim Spielstart. Beim Abgeben und Beitreten geht
/// das Ereignis damit vor der Antwort auf das Kommando hinaus.
///
///
/// Das Ende des Spiels (RAD_OnGameFinished_t): erst Sieger, Grund und die Punkte
/// jedes Mitspielers an jeden Client (send_game_finished), dann an das Backend
/// (report_game_finished) -- die Clients sollen das Ergebnis haben, bevor das
/// Backend aufraeumt. Ans Backend auch ohne Verbindung zu den Clients: das Spiel
/// ist vorbei, ob es jemand sieht oder nicht.
///
/// Danach nimmt die Steuerung kein Kommando mehr an
/// (RAD_CONTROL_ERROR_GAME_FINISHED). Zurueckgesetzt wird erst vor dem naechsten
/// Start (RAD_ControlResetGame).
///
static void on_game_finished(void *user_argument, RAD_UserId_t winner, RAD_GameEndReason_t reason)
{
    const RAD_ServerTurnTarget_t *target = (const RAD_ServerTurnTarget_t *)user_argument;
    // Sieger und Grund stehen schon im Log: das Spiel meldet sein Ende selbst
    // (game/control/victory). Hier geht es nur noch um das Weitermelden.
    (void)reason;

    const ZUC_Api_t api = *target->api;
    const RAD_Control_t control = *target->control;
    if(control == NULL)
    {
        RAD_LogWarning(RAD_SERVER_LOG_NAME, "Spielende nicht gemeldet -- keine Steuerung");
        return;
    }

    if(api != NULL)
    {
        send_game_finished(control, api, ZUC_MESSAGE_BROADCAST);
    }
    else
    {
        RAD_LogWarning(RAD_SERVER_LOG_NAME, "Spielende nicht an die Clients gemeldet -- noch keine Verbindung");
    }

    report_game_finished(control, winner, target->game_finished_command);
}

///
/// Das Spielende an das Backend (interface/game_report.h): wer gewonnen und
/// wer verloren hat, ueber ihre Kennungen, oder "draw". Das Programm laeuft
/// neben dem Server weiter; was daraus wurde, holt die Hauptschleife ab
/// (RAD_ReportCollectFinished).
///
static void report_game_finished(RAD_Control_t control, RAD_UserId_t winner, const char *command)
{
    if(command == NULL)
    {
        RAD_LogWarning(RAD_SERVER_LOG_NAME, "Spielende nicht ans Backend gemeldet -- %s nicht gesetzt",
                       RAD_SERVER_GAME_FINISHED_COMMAND_VARIABLE);
        return;
    }

    const int32_t number_of_players = RAD_ControlNumberOfPlayers(control);
    RAD_UserId_t players[(number_of_players > 0) ? number_of_players : 1];
    for(int32_t i = 0; i < number_of_players; ++i)
    {
        players[i] = RAD_ControlPlayerAt(control, i);
    }

    RAD_GameReport_t report;
    if(!RAD_GameReportFromResult(winner, players, number_of_players, &report))
    {
        RAD_LogWarning(RAD_SERVER_LOG_NAME, "Spielende nicht ans Backend gemeldet -- keine zwei Mitspieler mit Kennung");
        return;
    }
    RAD_ReportGameFinished(command, &report);
}

///
/// Wie das Spiel ausgegangen ist (NetGameFinishedEvent): Sieger, Grund und die
/// Punkte jedes Mitspielers -- an jeden Client in dem Moment, in dem es endet
/// (on_game_finished), und danach an den Anfragenden mit jeder Antwort auf eine
/// Discover-Anfrage (send_discover_events), damit es auch erfaehrt, wer erst
/// spaeter verbindet. Nur fuer ein Spiel, das vorbei ist.
///
static void send_game_finished(RAD_Control_t control, ZUC_Api_t api, uint64_t target)
{
    const RAD_UserId_t winner = RAD_ControlWinner(control);
    const RAD_GameEndReason_t reason = RAD_ControlEndReason(control);

    const int32_t number_of_players = RAD_ControlNumberOfPlayers(control);
    RAD_UserId_t players[(number_of_players > 0) ? number_of_players : 1];
    int32_t scores[(number_of_players > 0) ? number_of_players : 1];
    for(int32_t i = 0; i < number_of_players; ++i)
    {
        players[i] = RAD_ControlPlayerAt(control, i);
        scores[i] = RAD_ControlScore(control, players[i]);
        RAD_LogDebug(RAD_SERVER_LOG_NAME, "-> finished: 0x%" PRIx64 " hat %d Punkte", players[i], (int)scores[i]);
    }

    uint8_t message[RAD_SERVER_MESSAGE_SIZE];
    uint16_t message_size = 0;
    const RAD_NetCodecResult_t result =
        RAD_SerializeGameFinishedEventToMessage(winner, reason, players, scores, (size_t)number_of_players,
                                                message, (uint16_t)sizeof(message), &message_size);
    send_packed(api, target, result, message, message_size, "finished");
}

static void on_turn_changed(void *user_argument, RAD_UserId_t current_user)
{
    const RAD_ServerTurnTarget_t *target = (const RAD_ServerTurnTarget_t *)user_argument;
    const ZUC_Api_t api = *target->api;
    if(api == NULL)
    {
        RAD_LogInfo(RAD_SERVER_LOG_NAME, "Zugwechsel auf 0x%" PRIx64 " nicht gemeldet -- noch keine Verbindung", current_user);
        return;
    }

    uint8_t message[RAD_SERVER_MESSAGE_SIZE];
    uint16_t message_size = 0;
    const RAD_NetCodecResult_t result =
        RAD_SerializeCurrentPlayerEventToMessage(current_user, message, (uint16_t)sizeof(message), &message_size);
    send_packed(api, ZUC_MESSAGE_BROADCAST, result, message, message_size, "current_player");

    const RAD_Control_t control = *target->control;
    if(control != NULL)
    {
        send_round(control, api, ZUC_MESSAGE_BROADCAST);
        // Die Einheiten je Spieler: jeder nur, was er kennen darf.
        for(int32_t c = 0; c < RAD_SERVER_MAX_CONNECTIONS; ++c)
        {
            if(connections[c].user != RAD_USER_NONE)
            {
                send_units(control, api, connections[c].code, connections[c].user);
            }
        }
    }
}

///
/// @brief Fuehrt ein gelesenes Kommando aus und beantwortet es.
///
/// Gerufen nur aus dispatch_message().
///
/// @param[in] control        Das Spiel.
/// @param[in] api            Die Zucchini-Api, ueber die geantwortet wird.
/// @param[in] source         Der Zucchini-Code des Absenders.
/// @param[in] sender         Seine Spieler-Id aus dem Kopf der Nachricht.
/// @param[in] command        Das Kommando, wie es gelesen wurde.
/// @param[in] correlation_id Die Correlation-Id der Anfrage; geht mit der Antwort
///                           zurueck. Leer: die Antwort traegt keine.
///
static void handle_command(RAD_Control_t control, ZUC_Api_t api, uint64_t source, RAD_UserId_t sender,
                           RAD_Command_t command, const char *correlation_id)
{
    // Der Absender ist der aus dem Kopf der Nachricht: das Kommando selbst nennt
    // keinen (request.h).
    command.header.user = sender;

    log_command(&command);

    // Wer sendet, spielt mit -- und das entscheidet sich hier, nicht in control/:
    // einen Beitritt gibt es im Protokoll nicht. Es gibt kein Kommando dafuer, und
    // eine getrennte Verbindung meldet Zucchini dem Server auch nicht --
    // ZUC_ApiReceive bringt die Bytes und den Code des Absenders, aber kein
    // Kommen und Gehen. Solange das so bleibt, ist das
    // erste Kommando eines Benutzers sein Beitritt, und gehen tut niemand mehr;
    // RAD_ControlRemoveUser hat keinen Aufrufer. Sobald das Protokoll ein Join und
    // ein Leave kennt, stehen die beiden Aufrufe an dessen Stelle -- an dieser
    // hier, denn hier kommen die Nachrichten an.
    const RAD_ControlResult_t joined = RAD_ControlAddUser(control, command.header.user);
    if(joined != RAD_CONTROL_OK)
    {
        RAD_LogWarning(RAD_SERVER_LOG_NAME, "#%" PRIu64 " von 0x%" PRIx64 ": nicht aufgenommen -- %s",
                       command.header.sequence, command.header.user, RAD_ControlResultText(joined));
    }

    // Die Antwort kommt fertig aus control/ zurueck, "value" eingeschlossen: was
    // der Server ueber das Kommando zu sagen hat, weiss nur die Stelle, die es
    // geprueft und ausgefuehrt hat.
    const RAD_CommandResponse_t response = RAD_ControlExecuteCommand(control, &command);

    // "success"/"description" statt "value": interface/response.h kennt
    // RAD_ControlResult_t nicht (die Schnittstelle deutet kein Kommando), also
    // wird hier gedeutet, nicht dort -- dieselbe Stelle, die "value" bisher
    // schon fuers Log in Text uebersetzt hat.
    const RAD_ControlResult_t control_result = (RAD_ControlResult_t)response.value;
    const bool success = (control_result == RAD_CONTROL_OK);
    const char *description = RAD_ControlResultText(control_result);

    RAD_LogDebug(RAD_SERVER_LOG_NAME, "#%" PRIu64 " von 0x%" PRIx64 ": %s (%d Mitspieler)",
                 command.header.sequence, command.header.user, description, RAD_ControlNumberOfPlayers(control));

    // Hat eine Einheit gezogen oder angegriffen, geht ihr neuer Stand vor der
    // Antwort hinaus, wie beim Aufstellen (player_unit_deployed): wer sie kennen
    // darf, sieht daran, was sie in diesem Zug noch darf. Nach einem Angriff dazu die
    // getroffene, mit dem, was ihr geblieben ist.
    if(success && (command.header.type == RAD_COMMAND_TYPE_MOVE_UNIT))
    {
        send_unit(control, api, command.command.move_unit.unit);
    }
    else if(success && (command.header.type == RAD_COMMAND_TYPE_ATTACK))
    {
        send_unit(control, api, command.command.attack.unit);
        send_unit_at(control, api, command.command.attack.x, command.command.attack.y);
    }

    uint8_t message[RAD_SERVER_MESSAGE_SIZE];
    uint16_t message_size = 0;

    const RAD_NetCodecResult_t serialize_result = RAD_SerializeCommandResponseToMessage(
        &response, success, description, correlation_id, message, (uint16_t)sizeof(message), &message_size);

    if(serialize_result != RAD_NET_CODEC_OK)
    {
        RAD_LogWarning(RAD_SERVER_LOG_NAME, "-> Antwort auf #%" PRIu64 " nicht gepackt: %s", response.header.sequence, RAD_NetCodecResultText(serialize_result));
        return;
    }

    // Nur an den Absender: die Antwort traegt seine Sequenznummer, ein anderer
    // Client koennte mit ihr nichts anfangen. Was sich am Spiel geaendert hat,
    // ist vorher schon als Ereignis an alle gegangen.
    if(!send_message(api, source, message, message_size))
    {
        RAD_LogWarning(RAD_SERVER_LOG_NAME, "-> Antwort auf #%" PRIu64 " nicht abgeschickt -- Ringpuffer voll?", response.header.sequence);
        return;
    }

    RAD_LogDebug(RAD_SERVER_LOG_NAME, "-> #%" PRIu64 " beantwortet, %u Bytes", response.header.sequence, message_size);
}


///
/// @brief Bearbeitet eine Nachricht, deren Absender schon gelesen ist: als
///        Discover-, Reserve- oder Einheiten-Anfrage, sonst als Kommando.
///
/// Ist die **einzige** Stelle, die die Correlation-Id anfasst
/// (radish/logging/logging.h): sie setzt die, die der Client mitschickt
/// (#RAD_Request_t::correlation_id), sobald die Anfrage gelesen ist, und nimmt sie
/// wieder weg, wenn sie bearbeitet ist. Alles dazwischen -- Kommando, Antworten,
/// und was das Spiel dabei synchron meldet (Einheiten, Zugwechsel, Spielende) --
/// traegt dieselbe Id. Die Id ist freiwillig: schickt der Client keine (oder keine
/// gueltige), wird keine gesetzt, und die Zeilen stehen mit "-". Was vor dem Lesen
/// liegt, das Verbinden des Absenders (connect_player) und die Warnung zu einer
/// unlesbaren Anfrage, steht ebenfalls mit "-".
///
/// @param[in] control Das Spiel.
/// @param[in] api     Die Zucchini-Api, ueber die geantwortet wird.
/// @param[in] events  Der Event-Manager des Spiels, fuer neue Spieler.
/// @param[in] source  Der Zucchini-Code, von dem die Nachricht kam (ZUC_ApiReceive) --
///                    dorthin geht die Antwort, auf eine Discover-Anfrage wie auf ein
///                    Kommando.
/// @param[in] sender  Der Absender aus dem Kopf der Nachricht.
/// @param[in] data    Die NetUserRequest ohne den Kopf, den das Backend davorsetzt.
/// @param[in] size    Die Laenge von @p data.
///
static void dispatch_message(RAD_Control_t control, ZUC_Api_t api, RAD_EventManager_t *events,
                             uint64_t source, RAD_UserId_t sender, const uint8_t *data, uint16_t size)
{
    // Wer schreibt, ist unter "source" zu erreichen -- mit jeder Nachricht neu,
    // auch einer Discover-Anfrage, die meist die erste ist (connect_player).
    connect_player(events, api, sender, source);

    RAD_Request_t request;
    const RAD_NetCodecResult_t parse_result = RAD_ParseRequestFromMessage(data, size, &request);
    if(parse_result != RAD_NET_CODEC_OK)
    {
        RAD_LogWarning(RAD_SERVER_LOG_NAME, "<- %u Bytes von 0x%" PRIx64 " verworfen: %s", size, sender, RAD_NetCodecResultText(parse_result));
        return;
    }

    // Leer heisst: der Client hat keine geschickt; das wirkt wie Loeschen.
    RAD_LogSetCorrelationId(request.correlation_id);

    switch(request.kind)
    {
        case RAD_REQUEST_DISCOVER:
            // Beantwortet mit drei Spiel-Ereignissen und den Feldern des
            // Ausschnitts (send_discover_events).
            RAD_LogDebug(RAD_SERVER_LOG_NAME, "<- discover von 0x%" PRIx64 " (%" PRIu32 ",%" PRIu32 ") %" PRIu32 "x%" PRIu32,
                         sender, request.discover.x, request.discover.y, request.discover.w, request.discover.h);
            send_discover_events(control, api, source, sender, &request.discover);
            break;

        case RAD_REQUEST_DISCOVER_RESERVE:
            RAD_LogDebug(RAD_SERVER_LOG_NAME, "<- discover_reserve von 0x%" PRIx64, sender);
            send_reserve_units(control, api, source);
            break;

        case RAD_REQUEST_DISCOVER_UNITS:
            RAD_LogDebug(RAD_SERVER_LOG_NAME, "<- discover_units von 0x%" PRIx64, sender);
            send_units(control, api, source, sender);
            break;

        case RAD_REQUEST_COMMAND:
            handle_command(control, api, source, sender, request.command, request.correlation_id);
            break;
    }

    RAD_LogClearCorrelationId();
}

///
/// @brief Nimmt eine Nachricht aus dem Ringpuffer entgegen und reicht sie mit ihrem
///        Absender an dispatch_message() weiter.
///
/// Zuerst der Absender: die ersten 8 Byte setzt das Backend, nicht der Client
/// (RAD_ParseSenderFromMessage()). Laesst sich dieser Kopf nicht lesen, wird die
/// Nachricht verworfen; die Zeile dazu steht ohne Correlation-Id, mit "-".
///
/// @param[in] control  Das Spiel.
/// @param[in] api      Die Zucchini-Api, ueber die geantwortet wird.
/// @param[in] events   Der Event-Manager des Spiels, fuer neue Spieler.
/// @param[in] source   Der Zucchini-Code, von dem die Nachricht kam (ZUC_ApiReceive).
/// @param[in] raw      Die Nachricht samt Kopf, wie sie aus dem Ringpuffer kommt.
/// @param[in] raw_size Die Laenge von @p raw.
///
static void handle_message(RAD_Control_t control, ZUC_Api_t api, RAD_EventManager_t *events,
                           uint64_t source, const uint8_t *raw, uint16_t raw_size)
{
    RAD_UserId_t sender = RAD_USER_NONE;
    const uint8_t *data = NULL;
    uint16_t size = 0;
    const RAD_NetCodecResult_t sender_result = RAD_ParseSenderFromMessage(raw, raw_size, &sender, &data, &size);
    if(sender_result != RAD_NET_CODEC_OK)
    {
        RAD_LogWarning(RAD_SERVER_LOG_NAME, "<- %u Bytes verworfen: %s", raw_size, RAD_NetCodecResultText(sender_result));
        return;
    }

    dispatch_message(control, api, events, source, sender, data, size);
}

int main(int argc, char **argv)
{
    // Zeilenweise, damit die Ausgabe auch in einer Pipe oder im Container
    // mitlaeuft statt blockweise anzukommen.
    setvbuf(stdout, NULL, _IOLBF, 0);

    signal(SIGINT, handle_signal);
    signal(SIGTERM, handle_signal);
    signal(SIGUSR1, handle_game_start_signal);

    if((argc != 2) || (argv[1][0] == '\0'))
    {
        RAD_LogError(RAD_SERVER_LOG_NAME, "Aufruf: %s <zucchini-name>", argv[0]);
        return 1;
    }
    const char *interface_name = argv[1];

    // Das Log so frueh wie moeglich, aber erst nach dem Aufruf: der Zucchini-Name
    // ist die Instanz in jeder Zeile. Was davor kommt, geht ohnehin nach stdout.
    // Laesst sich die Datei nicht oeffnen, laeuft der Server trotzdem -- das Log
    // geht dann nach stdout, und dort steht auch, warum.
    const char *log_path = path_from_environment(RAD_SERVER_LOG_PATH_VARIABLE);
    if(!RAD_LogInitialize(log_path, interface_name, getenv(RAD_SERVER_LOG_LEVEL_VARIABLE)))
    {
        RAD_LogWarning(RAD_SERVER_LOG_NAME, "Log-Datei %s nicht geoeffnet -- %s. Das Log geht nach stdout.",
                       log_path, strerror(errno));
    }

    // Die Welt, mit der das Spiel beginnt, aus der Umgebung und nicht als zweites
    // Argument: sie ist eine Einstellung des Betriebs und keine des einzelnen
    // Starts. Das Image setzt sie auf die Standardwelt, die es mitbringt
    // (docker/game-server/Dockerfile); auf dem Host fehlt sie meist, und dann
    // bleibt es beim Raster aus Grund. Leer zaehlt wie nicht gesetzt.
    const char *world_path = getenv(RAD_SERVER_WORLD_PATH_VARIABLE);
    if((world_path != NULL) && (world_path[0] == '\0'))
    {
        world_path = NULL;
    }

    // Woher das Spiel kommt, entscheidet main nicht: es holt es aus dem Loader
    // und reicht es an die Steuerung weiter. Warum keines zustande kam, steht
    // dann schon im Log -- nur der Loader kennt den Grund.
    //
    // Zwei Zeiger und nicht einer: an einem Spiel haengt sein Event-Manager, und
    // beide gehen zusammen weg. Was das heisst, weiss der Loader
    // (RAD_ControlGame_t) -- main traegt das Paar weiter und gibt es zurueck.
    //
    // Die Api steht schon hier, angelegt wird sie erst unten: der Zugwechsel und
    // das Spielende bekommen einen Zeiger auf diese Variable (on_turn_changed),
    // ebenso auf die Steuerung. Die Ereignisse der Einheiten gehen je Spieler
    // hinaus und bekommen die Api mit seinem Eintrag (connect_player).
    ZUC_Api_t api = NULL;
    RAD_Control_t control = NULL;
    const char *game_finished_command = path_from_environment(RAD_SERVER_GAME_FINISHED_COMMAND_VARIABLE);
    const RAD_ServerTurnTarget_t turn_target = {
        .api = &api,
        .control = &control,
        .game_finished_command = game_finished_command
    };

    RAD_EventCallbacks_t event_callbacks = {
        .tile_changed = {
            .added = RAD_OnTileAddedToGame,
            .removed = RAD_OnTileRemovedFromGame,
            .changed = RAD_OnTileStateChanged
        },
        // Ohne Empfaenger nur ins Log: an die Spieler gehen die Ereignisse je
        // Spieler (connect_player).
        .unit_changed = {
            .user_argument = NULL,
            .spawned = log_unit_deployed,
            .destroyed = log_unit_destroyed,
            .moved = log_unit_moved,
            .attacked = log_unit_attacked,
            .sighted = log_unit_sighted,
            .lost = log_unit_lost
        },
        .turn_changed = {
            .user_argument = (void *)&turn_target,
            .changed = on_turn_changed
        },
        .game_changed = {
            .user_argument = (void *)&turn_target,
            .finished = on_game_finished
        }
    };
    RAD_ControlGame_t loaded = RAD_ControlCreateGame(world_path, & event_callbacks);
    if(loaded.game == NULL)
    {
        RAD_LogError(RAD_SERVER_LOG_NAME, "Kein Spiel -- Abbruch.");
        RAD_LogClose();
        return 1;
    }

    // Die Steuerung bekommt das Spiel geliehen und wird deshalb vor ihm abgebaut.
    // Wer mitspielt, steht im Spiel selbst; geaendert wird es aber nur ueber die
    // Steuerung -- RAD_ControlAddUser und RAD_ControlBindUserUnit.
    control = RAD_CreateControl(loaded.game);
    if(control == NULL)
    {
        RAD_LogError(RAD_SERVER_LOG_NAME, "Steuerung nicht angelegt -- kein Speicher.");
        RAD_ControlDestroyGame(&loaded);
        RAD_LogClose();
        return 1;
    }

    api = ZUC_CreateApi(interface_name);
    if(api == NULL)
    {
        RAD_LogError(RAD_SERVER_LOG_NAME, "Zucchini-Api '%s' nicht angelegt.", interface_name);
        RAD_DestroyControl(&control);
        RAD_ControlDestroyGame(&loaded);
        RAD_LogClose();
        return 1;
    }

    // Die PID-Datei erst jetzt: lange nach dem Handler fuer SIGUSR1 (siehe oben),
    // und erst wenn der Server wirklich laeuft -- bei jedem Abbruch davor bliebe
    // sonst eine PID liegen, hinter der kein Server mehr steht.
    const char *game_start_path = path_from_environment(RAD_SERVER_GAME_START_PATH_VARIABLE);
    const char *pid_path = path_from_environment(RAD_SERVER_PID_PATH_VARIABLE);
    if(pid_path != NULL && !write_pid_file(pid_path))
    {
        RAD_LogWarning(RAD_SERVER_LOG_NAME, "PID-Datei %s nicht geschrieben -- Spielstarts erreichen diesen Server nicht.", pid_path);
        pid_path = NULL;
    }

    RAD_LogInfo(RAD_SERVER_LOG_NAME, "An Zucchini-Instanz '%s' angebunden. Beenden mit SIGINT/SIGTERM.", interface_name);

    // Ungleich 0 nur, wenn der Server ohne Spiel dasteht (RAD_ControlResetGame) --
    // supervisord startet ihn dann neu.
    int exit_code = 0;

    // Wie lange eine Nachricht dauert, seit dem Start (control/message_timing.h).
    RAD_MessageTiming_t timing;
    RAD_MessageTimingInitialize(&timing);

    while(!terminate)
    {
        uint8_t message[RAD_SERVER_MESSAGE_SIZE];
        uint16_t size = 0;
        uint64_t source = 0;
        const uint64_t measured_before = timing.count;

        // Erst den Ringpuffer leerraeumen, dann warten: ein Wakeup steht fuer
        // "es liegt etwas an", nicht fuer "genau eine Nachricht".
        while(0 == ZUC_ApiReceive(api, &source, message, &size))
        {
            const uint64_t start = RAD_MessageTimingNow();
            handle_message(control, api, loaded.event_manager, source, message, size);
            RAD_MessageTimingAdd(&timing, RAD_MessageTimingNow() - start);
        }

        // Meldungen des Spielendes, die inzwischen fertig sind, ins Log.
        RAD_ReportCollectFinished();

        // Ein neuer Spielstart: erst zuruecksetzen, dann einrichten. Ohne Datei
        // ist kein Spiel angesetzt (Abbruch im Backend) -- dann bleibt das Spiel,
        // wie es ist, auch ein beendetes (load_game_start).
        if(game_start_changed)
        {
            game_start_changed = 0;
            if(game_start_path != NULL && access(game_start_path, F_OK) == 0)
            {
                // Der neue Event-Manager kennt keine Abos, und die Codes sind neu.
                forget_connections();
                if(!RAD_ControlResetGame(&loaded, &control, world_path, &event_callbacks))
                {
                    RAD_LogError(RAD_SERVER_LOG_NAME, "Ohne Spiel geht es nicht weiter -- Abbruch.");
                    exit_code = 1;
                    break;
                }
                load_game_start(control, game_start_path);
            }
            else if(game_start_path != NULL)
            {
                RAD_LogInfo(RAD_SERVER_LOG_NAME, "Spielstart: keine Datei unter %s -- kein Spiel angesetzt.", game_start_path);
            }
        }

        // Die Werte seit dem Start, aber nur, wenn in diesem Durchlauf eine
        // Nachricht dazukam: sonst stuende ohne Verkehr jede Sekunde dieselbe Zeile
        // im Log.
        if(timing.count != measured_before)
        {
            RAD_LogDebug(RAD_SERVER_LOG_NAME, "Bearbeitung seit Start: %" PRIu64 " Nachrichten, max %.3f ms, avg %.3f ms",
                         timing.count,
                         (double)timing.max_ns / 1e6,
                         (double)RAD_MessageTimingAverage(&timing) / 1e6);
        }

        // Ein Signal unterbricht das Warten (poll in ZUC_ApiWait) -- ein Spielstart
        // kommt also gleich an und nicht erst nach Ablauf der Wartezeit.
        ZUC_ApiWait(api, RAD_SERVER_WAIT_TIMEOUT_MS);
    }

    RAD_LogInfo(RAD_SERVER_LOG_NAME, "Ende.");

    if(pid_path != NULL)
    {
        unlink(pid_path);
    }

    ZUC_DestroyApi(&api);
    RAD_DestroyControl(&control);
    RAD_ControlDestroyGame(&loaded);

    // Zuletzt: was beim Abbauen noch gemeldet wird, soll in der Datei landen.
    RAD_LogClose();

    return exit_code;
}
