#include <SDL2/SDL.h>
#include <emscripten/emscripten.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#include <radish/view/rendering/iso_map.h>
#include <radish/view/rendering/iso_object.h>
#include <radish/view/rendering/iso_tile_images.h>
#include <radish/view/rendering/iso_effect_images.h>
#include <radish/view/rendering/iso_unit_images.h>
#include <radish/io/net_codec.h>
#include <radish/io/net_event_handler.h>
#include <radish/io/net_inbox.h>
#include <radish/io/net_request.h>
#include <radish/io/net_session.h>
#include <radish/io/net_event_manager.h>
#include <radish/model/world.h>
#include <radish/view/focus.h>
#include <radish/view/view.h>
#include <radish/logging/logging.h>

/// Unter diesem Namen meldet die Datei ins Log (radish/logging/logging.h, Feld name).
#define RAD_CLIENT_LOG_NAME "main"

///
/// Die Groesse des Fensters, in Pixeln. Nur hier: niemand sonst im Client
/// rechnet damit.
///
#define WINDOW_WIDTH (1280)
#define WINDOW_HEIGHT (960)
#define MAX_INPUT_LENGTH 64
///
/// Dieselbe Schrift wie im Frontend: Michroma (assets/fonts/michroma/), nur der
/// Schnitt 400 -- wie dort. Als Bitmap-Atlas in 32 Pixeln (view/rendering/font.h);
/// FONT_SIZE verkleinert ihn.
///
#define FONT_PATH "/assets/fonts/michroma/michroma_32.fnt"
#define FONT_SIZE 16

///
/// Breite und Hoehe einer Discover-Anfrage, die die ganze Welt meint: groesser
/// als jede Welt, den Rest schneidet der Server ab.
///
#define RAD_DISCOVER_WHOLE_WORLD UINT32_MAX

typedef enum
{
    ZUC_STATE_CONNECTING = 0,
    ZUC_STATE_OPEN = 1,
    ZUC_STATE_CLOSED = 2
} ZucConnectionState;

///
/// Fenster, Renderer und Schrift (view/view.h). Nur ein Zeiger: RAD_CreateView
/// legt sie selbst an.
///
static RAD_RootView_t *view;

static ZucConnectionState connection_state = ZUC_STATE_CONNECTING;

static RAD_IsoMap_t *map = NULL;


///
/// Was der Client von der Welt weiss (model/world.h), gefuellt aus dem, was der
/// Server schickt.
///
static RAD_ClientWorld_t world;

///
/// Was gerade im Fokus steht (view/focus.h). Schreibt die IsoMapView, liest
/// die RootView bei einem Klick; anfangs nichts.
///
static RAD_ClientFocus_t focus = { .tile = NULL };

///
/// Verteilt, was der Server ueber die Verbindung schickt
/// (io/net_event_manager.h). Nur ein Zeiger: RAD_CreateNetEventManager legt ihn
/// selbst an.
///
static RAD_NetEventManager_t *net_event_manager;

///
/// Was der Server geschickt hat und noch nicht gelesen ist (io/net_inbox.h).
/// RAD_OnMessageReceived legt hinein, RAD_EMCC_OnNewFrame holt heraus -- erst,
/// wenn die View abgespielt hat, was die vorige Nachricht ausgeloest hat. Nur
/// ein Zeiger: RAD_CreateIoNetInbox legt sie selbst an.
///
static RAD_IoNetInbox_t *net_inbox;

///
/// Was der Client ueber seine Verbindung weiss (io/net_session.h): die Anfragen
/// schreiben hinein, die Abonnenten von net_event_manager lesen daraus.
///
static RAD_IoNetSession_t net_session = {
    .own_player_id = RAD_NET_USER_NONE,
    .next_sequence = 1,
    .last_discover_request = { .sent = false, .x = 0, .y = 0, .w = 0, .h = 0 }
};

///
/// Was die Abonnenten von net_event_manager brauchen (io/net_event_handler.h).
/// Die Zeiger setzt main().
///
static RAD_IoNetEventHandlerContext_t net_event_context = { .session = &net_session };

///
/// Setzt die eigene Spieler-Id aus der Kennung, die das Backend beim Verbinden
/// schickt ({"type": "identity"}, radish/backend/api/interfaces/player/views/consumers.py). Gerufen von
/// der einbettenden Seite (frontend/src/app/shared/game-canvas/
/// game-canvas.component.ts) ueber Module.ccall. Eine Kennung, die keine ist,
/// laesst die bisherige Id stehen.
///
EMSCRIPTEN_KEEPALIVE
void RAD_ClientSetPlayerId(const char *identifier)
{
    const RAD_NetUserId_t id = RAD_NetUserIdFromIdentifier(identifier);
    if(id == RAD_NET_USER_NONE)
    {
        RAD_LogWarning(RAD_CLIENT_LOG_NAME, "Keine gueltige Spieler-Kennung: %s", identifier ? identifier : "(null)");
        return;
    }

    net_session.own_player_id = id;
    RAD_LogInfo(RAD_CLIENT_LOG_NAME, "Spieler-Id 0x%llx (%s)", (unsigned long long)id, identifier);
}

///
/// Wird von der einbettenden Seite gerufen, sobald Bytes vom Server eintreffen
/// (frontend/.../game-canvas.component.ts, forwardToWasm), also nicht aus
/// RAD_EMCC_OnNewFrame(): die Antwort trifft irgendwann zwischen zwei Bildern
/// ein. Unterbrechen kann sie den Frame nicht -- JS ist einthreadig und
/// RAD_EMCC_OnNewFrame() laeuft durch.
///
/// **Gelesen wird hier nichts**: die Bytes kommen nur in die Inbox (net_inbox),
/// abgearbeitet werden sie in RAD_EMCC_OnNewFrame().
///
EMSCRIPTEN_KEEPALIVE
void RAD_OnMessageReceived(const uint8_t *data, int length)
{
    if(length < 0)
    {
        return;
    }

    if(net_inbox == NULL)
    {
        RAD_LogWarning(RAD_CLIENT_LOG_NAME, "<- %d Bytes verworfen: noch keine Inbox", length);
        return;
    }

    const RAD_NetCodecResult_t result = RAD_NetEnqueueServerMessage(net_inbox, data, (size_t)length);

    if(result != RAD_NET_CODEC_OK)
    {
        RAD_LogWarning(RAD_CLIENT_LOG_NAME, "<- %d Bytes verworfen: %s", length, RAD_NetCodecResultText(result));
    }
}

EMSCRIPTEN_KEEPALIVE
void zuc_on_connection_state(int state)
{
    connection_state = (ZucConnectionState)state;
    RAD_LogInfo(RAD_CLIENT_LOG_NAME, "%s", state == ZUC_STATE_OPEN ? "Verbindung offen" :
                                           state == ZUC_STATE_CLOSED ? "Verbindung getrennt" : "Verbinde...");

    // Sobald die Verbindung offen ist, die Welt anfragen -- auch nach einem
    // Neuaufbau, dann braucht der Client den aktuellen Stand. Erst hier und nicht in main(): main() laeuft, bevor die einbettende
    // Seite Module.sendToChannel setzt (frontend/.../game-canvas.component.ts),
    // eine Anfrage von dort wuerde verworfen.
    if(connection_state != ZUC_STATE_OPEN || map == NULL)
    {
        return;
    }

    // Zuerst alle Einheiten der Spieler, gleich wo sie stehen: ein Feld aus der
    // Discover-Antwort stellt seine Einheit nur auf, wenn die Welt sie schon kennt
    // (RAD_ClientWorldApplyTile). Das setzt voraus, dass der Server die Anfragen
    // in der Reihenfolge beantwortet, in der sie hinausgehen.
    RAD_IoNetRequestDiscoverUnits();

    // Die ganze Welt auf einmal, unabhaengig von der Kamera: der Server beschneidet
    // den Ausschnitt auf die Weltgroesse (game-server-core, send_discover_tiles).
    // Was ueber das Raster des Clients hinausgeht (RAD_ISO_MAP_SIZE), verwirft
    // RAD_IsoMapApplyTile.
    RAD_IoNetRequestDiscover(&net_session, 0, 0, RAD_DISCOVER_WHOLE_WORLD, RAD_DISCOVER_WHOLE_WORLD);

    // Danach die Reserven.
    RAD_IoNetRequestDiscoverReserve();
}

static void RAD_EMCC_OnNewFrame(void)
{
    // Erst abarbeiten, was der Server geschickt hat -- solange die View nichts
    // abspielt. Eine Nachricht, die einen Zug oder Schuss ausloest, haelt die
    // Inbox an, bis er durch ist; alle anderen laufen im selben Frame durch.
    // Vor RAD_UpdateView: das raeumt fertige Animationen ab, hier gilt also der
    // Stand nach dem letzten Bild.
    while(!RAD_IoNetInboxIsEmpty(net_inbox) && !RAD_ViewIsBusy(view))
    {
        const RAD_NetCodecResult_t result = RAD_NetDispatchServerMessage(net_event_manager, net_inbox);
        if(result != RAD_NET_CODEC_OK)
        {
            RAD_LogWarning(RAD_CLIENT_LOG_NAME, "<- Nachricht verworfen: %s", RAD_NetCodecResultText(result));
        }
    }

    RAD_UpdateView(view);

    // Nur bei offener Verbindung: sonst wirft Module.sendToChannel die Bytes
    // stillschweigend weg (einbettende Seite), und die Sequenznummern haetten Luecken,
    // die nach Verlust auf der Strecke aussehen.
    if(connection_state == ZUC_STATE_OPEN)
    {
        //send_test_move_command();
    }
}

int main(void)
{
    // Ohne Datei: jede Zeile geht nach stdout, im Browser also in die Konsole.
    // Die Stufe steht fest auf DEBUG -- im Browser gibt es keine Umgebung, aus der
    // sie kaeme. Welche Stufe eine Zeile hat, steht in ihr selbst.
    RAD_LogInitialize(NULL, "client", "debug");

    RAD_ClientWorldInit(&world);

    // Vor der RootView: ihre IsoMapView zeichnet die Map.
    map = RAD_CreateIsoMap();
    if(map == NULL)
    {
        RAD_LogError(RAD_CLIENT_LOG_NAME, "Keine Iso-Map -- Abbruch.");
        return 1;
    }

    net_event_manager = RAD_CreateNetEventManager();
    if(net_event_manager == NULL)
    {
        RAD_LogError(RAD_CLIENT_LOG_NAME, "Kein Net-Event-Manager -- Abbruch.");
        return 1;
    }

    net_inbox = RAD_CreateIoNetInbox();
    if(net_inbox == NULL)
    {
        RAD_LogError(RAD_CLIENT_LOG_NAME, "Keine Net-Inbox -- Abbruch.");
        return 1;
    }

    net_event_context.world = &world;

    RAD_NetEventManagerSubscribeToCommandResponseEvents(net_event_manager, (RAD_NetEventsCommandResponseCallback_t){
        .user_argument = &net_event_context,
        .received = RAD_IoNetOnCommandResponse,
        .deploy_received = RAD_IoNetOnDeployResponse,
        .end_turn_received = RAD_IoNetOnEndTurnResponse,
        .attack_received = RAD_IoNetOnAttackResponse
    });
    RAD_NetEventManagerSubscribeToGameEvents(net_event_manager, (RAD_NetEventsGameCallback_t){
        .user_argument = &net_event_context,
        .created = RAD_IoNetOnGameCreated,
        .finished = RAD_IoNetOnGameFinished,
        .round = RAD_IoNetOnRound,
        .current_player = RAD_IoNetOnCurrentPlayer,
        .players = RAD_IoNetOnPlayers,
        .world_size = RAD_IoNetOnWorldSize,
        .deploy_zone = RAD_IoNetOnDeployZone,
        .tiles = RAD_IoNetOnTiles,
        .reserve_unit = RAD_IoNetOnReserveUnit,
        .unit_deployed = RAD_IoNetOnUnitDeployed,
        .unit = RAD_IoNetOnUnit,
        .unit_moved = RAD_IoNetOnUnitMoved,
        .unit_attacked = RAD_IoNetOnUnitAttacked,
        .unit_destroyed = RAD_IoNetOnUnitDestroyed,
        .unit_sighted = RAD_IoNetOnUnitSighted,
        .unit_lost = RAD_IoNetOnUnitLost
    });
    RAD_NetEventManagerSubscribeToTileEvents(net_event_manager, (RAD_NetEventsTileCallback_t){
        .user_argument = &net_event_context,
        .created = RAD_IoNetOnTileCreated,
        .removed = RAD_IoNetOnTileRemoved,
        .changed = RAD_IoNetOnTileChanged
    });

    view = RAD_CreateView("Zucchini Client", WINDOW_WIDTH, WINDOW_HEIGHT, FONT_PATH, FONT_SIZE, map, &net_session, &world, &focus);
    if(view == NULL)
    {
        RAD_LogError(RAD_CLIENT_LOG_NAME, "Keine View -- Abbruch.");
        return 1;
    }

    // Nach der View: die Texturen brauchen ihren Renderer. Vor dem ersten Feld:
    // die kommen erst, wenn die Verbindung offen ist (zuc_on_connection_state).
    // Fehlt ein Bild, zeichnen die Felder ihren Wuerfel und die Einheiten ihr
    // Rechteck, ein Effekt bleibt unsichtbar -- kein Abbruch.
    RAD_IsoTileImagesLoad(RAD_ViewRenderer(view));
    RAD_IsoUnitImagesInit(RAD_ViewRenderer(view));
    RAD_IsoEffectImagesLoad(RAD_ViewRenderer(view));

    // Welche Explosion ein Angriff zeigt, waehlt jeder Client selbst
    // (RAD_IsoEffectRandomExplosion) -- je Start anders.
    srand((unsigned)time(NULL));

    RAD_LogInfo(RAD_CLIENT_LOG_NAME, "Zucchini-Client gestartet.");

    // Kehrt nicht zurueck: Emscripten wickelt den Stack ab und ruft danach nur
    // noch RAD_EMCC_OnNewFrame. Freigegeben wird in RAD_ClientShutdown.
    emscripten_set_main_loop(RAD_EMCC_OnNewFrame, 0, 1);
    return 0;
}

///
/// Gibt frei, was main() angelegt hat, und nullt die Zeiger: danach verwirft
/// RAD_OnMessageReceived alles, und zuc_on_connection_state fragt nichts mehr an.
///
static void RAD_ClientRelease(void)
{
    // Vor der View: die Texturen haengen an ihrem Renderer.
    RAD_IsoTileImagesFree();
    RAD_IsoUnitImagesFree();
    RAD_IsoEffectImagesFree();
    // Beendet auch SDL; das meldet seine Listener an Canvas, Dokument und Fenster ab.
    RAD_DestroyView(&view);
    // Nach der RootView: ihre IsoMapView legt laufende Zuege noch auf die Map zurueck.
    RAD_DestroyIsoMap(&map);
    RAD_DestroyNetEventManager(&net_event_manager);
    RAD_DestroyIoNetInbox(&net_inbox);
}

///
/// Haelt den Client an, wenn die einbettende Seite ihn verlaesst
/// (frontend/.../game-canvas.component.ts, ngOnDestroy): beendet die
/// Hauptschleife und gibt Views, SDL, Map, Net-Event-Manager und Inbox frei.
/// Ohne das liefe die Schleife nach dem Verlassen der Seite weiter.
///
/// Tut nichts, wenn der Client nicht laeuft: main() hat abgebrochen, oder er
/// ist schon angehalten.
///
EMSCRIPTEN_KEEPALIVE
void RAD_ClientShutdown(void)
{
    if(view == NULL)
    {
        return;
    }

    emscripten_cancel_main_loop();
    RAD_ClientRelease();
    RAD_LogInfo(RAD_CLIENT_LOG_NAME, "Bye Bye!");
}
