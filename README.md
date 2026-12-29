# radish

Rundenbasiertes Strategiespiel auf einer isometrischen Karte. Der Spielclient ist
in C geschrieben und läuft als WebAssembly im Browser; über den WebSocket des
Django-Backends spricht er mit einem Spielserver, ebenfalls in C, der per UDP
angebunden ist.

Das Repository fasst alle Teile zusammen: Spiellogik, Client und Server in C, das
Backend, die Verwaltung der Spielinstanzen und das Frontend (alles unter
`radish/`), dazu die Container-Definitionen, mit denen sich das Ganze lokal
starten lässt (`docker/`).

## Datenfluss

```
WASM-Client ⇄ Angular ══WebSocket══ Backend ══UDP══ zucchini_server ══Shared Memory══ server
(client/)     (frontend/) /ws/echo/ (EchoConsumer)  (Whitelist)       + FIFO          (game-server-core/)
```

Der WASM-Client hat selbst keine Verbindung. Was er schicken will, gibt er über
`zuc_js_send` (`radish/client/src/io/net_transport.c`) an das Frontend
(`Module.sendToChannel`,
[game-canvas.component.ts](radish/frontend/src/app/shared/game-canvas/game-canvas.component.ts)).
`GameSocketService`
([game-socket.service.ts](radish/frontend/src/app/core/game-socket.service.ts))
schickt es Base64-kodiert als `{"type": "command", "data": …}` über den WebSocket
`/ws/echo/?token=…` ans Backend. Dessen `EchoConsumer`
([consumers.py](radish/backend/api/interfaces/player/views/consumers.py)) öffnet je
Verbindung ein UDP-Socket zum `GameServer` des aktuellen Spiels und leitet in beide
Richtungen weiter. Was vom Spielserver zurückkommt, geht als binärer Frame an den
Browser, und das Frontend reicht es an `RAD_OnMessageReceived`
([main.c](radish/client/src/main.c)) weiter. Textframes sind kein Spielprotokoll:
der Ping des Backends und, gleich nach dem Verbinden, `{"type": "identity"}` mit der
eigenen Spieler-Id, die das Frontend per `RAD_ClientSetPlayerId` an den Client gibt.

Hinter dem Backend hängt der Server dieses Projekts. Aus Sicht von Zucchini ist er
ein lokaler Client: zwei Ringpuffer im Shared Memory plus eine FIFO zum Aufwecken,
gekapselt in der Zucchini-Api. Es sind also zwei Prozesse — `zucchini_server` nimmt
die UDP-Pakete an, `server` hält den Spielzustand. Das 8-Byte-Codefeld vor jedem
Paket wertet Zucchini selbst aus (Whitelist) und schneidet es ab. Gesetzt wird es
nicht vom Client, sondern vom WebSocket-Consumer im Backend, zusammen mit der
Spieler-Id dahinter ([access.py](radish/backend/api/domain/servers/access.py)):

```
[ Zucchini-Code 8 Byte ][ Spieler-Id 8 Byte ][ NetUserRequest vom Client ]
```

Der Code ist geheim — das Backend vergibt ihn je Spieler beim Spielstart, die
Instanz trägt ihn in die Whitelist ein, kein Client sieht ihn. Die Spieler-Id ist
öffentlich: die Kennung des Spielers, Zeichen für Zeichen in eine `uint64_t`
gepackt (`RAD_UserIdFromIdentifier`). Der Spielserver liest den Absender aus ihr
(`RAD_ParseSenderFromMessage`), und der Client bekommt seine eigene beim Verbinden,
um Eigenes von Fremdem zu unterscheiden.

Die Nachrichten selbst sind Protobuf ([radish/protobuf/](radish/protobuf/)): der
Client schickt eine `NetUserRequest` — ein Kommando oder eine Discover-Anfrage nach
Welt, Reserve oder Einheiten —, der Server antwortet mit einer `NetServerMessage`,
entweder der Antwort auf ein Kommando (`NetCommandResponse`) oder einem Ereignis
(`NetEvent`).

### Spielstart und Spielende

Startet der Host ein Spiel aus der Lobby, wählt er dabei die Karte, auf der gespielt
wird — eine der Karten, die Admins im Adminbereich unter „Karten“ pflegen
(`GameMap`, [api/domain/maps/](radish/backend/api/domain/maps/)). Das Backend ruft
dann synchron die Spielinstanz auf
([instance_client.py](radish/backend/api/domain/servers/instance_client.py)
→ `POST /api/instances/<name>/game/start/`, siehe
[radish/game-server/README.md](radish/game-server/README.md)). Im Body stehen die
beiden Spieler mit ihren Armeen, die Werte des Geländes und die Karte als
Weltdefinition (`"welt"`, dasselbe Format wie
[world.schema.json](radish/game/schema/world.schema.json)). Das Django der Instanz
trägt die Codes der beiden Spieler in die Zucchini-Whitelist ein
([whitelist.py](radish/game-server/instances/domain/whitelist.py)), legt die
Spieldaten als `spielstart.json` ab
([spielstart.schema.json](radish/game/schema/spielstart.schema.json)) und weckt
`server` mit `SIGUSR1`. Der setzt sein Spiel zurück und richtet es aus der Datei neu
ein, auf der Karte aus der Datei statt seiner Standardwelt — eine Instanz spielt also
nacheinander beliebig viele Spiele auf beliebigen Karten.

Ob das Spiel eine Karte so laden kann, prüft das Backend schon beim Speichern, nach
denselben Regeln wie der Weltleser des Spiels
([rules.py](radish/backend/api/domain/maps/rules.py) ↔
[world_definition.c](radish/game/src/serialization/world_definition.c)). Der
Spielserver prüft die Karte beim Lesen der Datei trotzdem noch einmal; lehnt er sie
ab, bleibt das Spiel leer, und der Grund steht im Log.

Ist ein Spiel vorbei, startet `server` das Programm aus
`RADISH_GAME_FINISHED_COMMAND` (im Container
[register_instance.py](docker/game-server/register_instance.py) `game-finished`),
das das Ergebnis beim Backend meldet (`POST /api/servers/<name>/game-finished/`).

## Verzeichnisse

| Pfad | Inhalt |
|---|---|
| `radish/` | CMake-Dachprojekt über die C-Teile `logging/`, `game/`, `protobuf/`, `client/` und `game-server-core/`; daneben Backend, game-server und Frontend |
| `radish/logging/` | Bibliothek `radish_logging` — das Log von Server und Spiellogik: eine Zeile je Meldung mit Zeit, Stufe, Correlation-Id, Instanz und Modul; Tests unter `test/` — siehe [docs/logging.md](docs/logging.md) |
| `radish/game/` | Bibliothek `radish_game` — Spiellogik: Spiel, Welt, Tiles, Einheiten, Kommandos, Ereignisse, Spielstart und das Laden der Weltdefinition; Tests unter `test/`, JSON-Schemas unter `schema/` |
| `radish/protobuf/` | Die Nachrichten zwischen Client und Server als `.proto`, übersetzt zur Bibliothek `radish_protobuf` |
| `radish/client/` | Das Wasm-Programm: Verbindung, eigenes Abbild der Welt und die isometrische Darstellung mit SDL2; Tests der SDL-freien Teile unter `test/`, Schemas der Bilddateien unter `schema/` |
| `radish/game-server-core/` | Das Host-Programm `server`: hält ein Spiel, hängt über die Zucchini-Api am Netz; Tests unter `test/` |
| `radish/cmake/` | CMake-Beiwerk: die Einbindung von `jsmn`, `zucchini`, `Unity`, `protobuf-c` und SDL |
| `radish/assets/` | Schrift des Clients und die Standardwelt (`worlds/default.json`), auf der eine Instanz spielt, wenn ein Spielstart keine Karte mitbringt. Die Schrift legt der Build einzeln nach `radish/web/assets/`. Einheiten-, Gelände- und Effektbilder und die Karten liegen nicht hier, sondern in der Datenbank (siehe „Startdaten“) |
| `radish/web/` | Build-Ziel des Wasm-Clients: `client.js` / `client.wasm` und unter `assets/` die Schrift mit Hash im Namen samt `manifest.json`; Einheiten-, Gelände- und Effektbilder ergänzt das Backend zur Laufzeit aus der Datenbank |
| `radish/frontend/` | Angular-Frontend: Login, Spielübersicht, Lobby mit Kartenwahl, Armeen, Spielansicht, Adminbereich (Rolle „Radish-Admin“, darunter der Karteneditor) — bindet `radish/web/` unter `/wasm/` ein — siehe [radish/frontend/README.md](radish/frontend/README.md) |
| `radish/backend/` | Django: Matchmaking, Armeen, Katalog, Karten, Prüfung der Keycloak-Tokens und der WebSocket zum Spielserver (`api/`); liefert `radish/frontend/` und `radish/web/` unter `/` bzw. `/wasm/` mit aus (`web/`) — siehe [radish/backend/README.md](radish/backend/README.md) |
| `radish/game-server/` | Django im game-server-Container: startet und bricht die Spiele seiner Instanzen ab — siehe [radish/game-server/README.md](radish/game-server/README.md) |
| `docker/` | Dockerfiles der fünf Images (`backend`, `backend-migrate`, `game-server`, `keycloak` und `keycloak-config` für den Server), Keycloak-Realm samt Login-Theme, Init-Skript der Datenbank |
| `deploy/` | Betrieb auf einem Server: Compose-Datei mit Caddy davor, `.env`-Generator — siehe [deploy/README.md](deploy/README.md) |
| `docs/` | Beschreibungen, die über ein Unterprojekt hinausgehen: [logging.md](docs/logging.md) (Zeilenformat, Stufen, Einstellen über `RADISH_LOG_LEVEL`/`RADISH_LOG_PATH`, Correlation-Id, Melden im Code), [rollen-und-berechtigungen.md](docs/rollen-und-berechtigungen.md) (welche Rolle was darf und wer sie vergibt, bisher für das Forum) |
| `scripts/` | Abhängigkeiten holen (`fetch-deps.sh`), Seed-Dump schreiben, Hilfen für Tokens, Spiele und das Anmelden eines Servers |

Nicht im Repository, aber zum Bauen nötig (siehe
[Externe Abhängigkeiten](#externe-abhängigkeiten)): `emsdk/`, `jsmn/`, `zucchini/`,
`protobuf-c/`, `Unity/`, `SDL/`, `SDL_image/`.

## Aufbau

Der C-Teil unter `radish/` besteht aus drei Bibliotheken und zwei Programmen, die
in genau eine Richtung voneinander abhängen:

```
   radish_game  ◄────  server  ────►  radish_protobuf  ◄────  client
   (Spiellogik)    (Host-Programm)     (Nachrichten)      (Wasm-Programm)
        │                │
        ▼                │
   radish_logging  ◄─────┘
       (Log)
```

Der Server hält das Spiel und benutzt dafür `radish_game`. Der Client kennt das
Spielmodul **nicht**: was er von der Welt weiß, kommt über die Verbindung und steht
in eigenen Typen (`client/src/model/`). Die einzige Schnittstelle zwischen beiden
sind die Nachrichten in `radish/protobuf/*.proto`. Damit steht die
Abhängigkeitsrichtung nicht nur in dieser Datei, sondern im Build: `radish_game`
kennt weder Rendering noch Netz und kann es auch nicht versehentlich benutzen.

Server und Spiellogik melden über `radish_logging`, eine Zeile je Meldung mit Zeit,
Stufe, Correlation-Id, Instanz und Modul — siehe [docs/logging.md](docs/logging.md).
Die Bibliothek hängt an nichts außer libc und POSIX und kennt keinen ihrer Nutzer;
der Client benutzt sie nicht.

Client und Server schließen sich im Build aus, weil ihre Umgebungen es tun: der
Client hängt an Emscripten, der Server an POSIX (Shared Memory, `mkfifo`,
`poll`). Welches der beiden gebaut wird, entscheidet allein die Toolchain —
siehe [Bauen](#bauen).

### `game/`

`game/` ist die Spiellogik und hängt nicht an ihrer Umgebung — kein SDL, kein
Emscripten, kein Netz, und sie selbst ruft kein POSIX. Zwei Ausnahmen gibt es, beide
`PRIVATE`: jsmn, ein Header-only-Parser ohne eigene Plattformannahmen, und das Log
`radish_logging`, das für seine Datei `open` und `write` braucht. Gemeldet wird
darüber, nicht mit `printf`. Ein Spiel besteht aus einer Welt,
eine Welt aus einem 2D-Raster von Tiles und einem Pool von Einheiten. Es gilt:
*pro Tile steht zu jedem Zeitpunkt höchstens eine Einheit.* Tile und Einheit kennen
beide die Position, geschrieben wird sie aber ausschließlich von
`RAD_WorldSpawnUnit`, `RAD_WorldDeployUnit`, `RAD_WorldMoveUnit` und
`RAD_WorldRemoveUnit` — so kann die Doppelbuchführung nicht auseinanderlaufen.
`RAD_WorldIsConsistent` prüft sie vollständig nach.

Einheiten werden über `RAD_UnitId_t` referenziert, den Slot-Index im Pool. Anders
als ein Zeiger kann er nicht baumeln, und er wird nie neu vergeben. Eine Einheit
durchläuft drei Zustände (`RAD_UnitState_t`): in der **Reserve** ist sie dem Spiel
bekannt, steht aber auf keinem Feld (`RAD_WorldAddReserveUnit`), auf dem **Feld**
steht sie nach `RAD_WorldDeployUnit`, und **zerstört** behält sie ihren Slot. Die
Werte aus der Armee — Einheitentyp, Bewegung, Mitglieder mit Profil und Waffen —
trägt sie in festen Feldern mit
([unit.h](radish/game/include/radish/game/model/unit/unit.h)).

Ein Kommando ist ein Anlass in Datenform: die Absicht, den Zustand zu ändern, ohne
ihn schon zu ändern
([command.h](radish/game/include/radish/game/control/command/command.h)). Sein Kopf
trägt neben Art und Sequenznummer den **Absender**: `RAD_UserId_t` aus
[user.h](radish/game/include/radish/game/user.h), die Kennung des Spielers als
`uint64_t`. Die Sequenznummer zählt je Benutzer, nicht über alle zusammen.
Ausgeführt wird ein Kommando über `RAD_GameExecuteCommand`
([game.h](radish/game/include/radish/game/game.h)); unter `game/src/control/`
liegt je Kommandoart ein Modul (`deploy_unit.c`, `move_unit.c`, `attack_unit.c`,
`end_turn.c`, dazu `unit_turn.c` für das, was Ziehen und Angreifen teilen), daneben
Sicht (`visibility.c`), Würfel (`dice.c`) und Sieg (`victory.c`). Was sich am Spiel
ändert, veröffentlicht es über den Event-Manager
([event_manager.h](radish/game/include/radish/game/control/events/event_manager.h)):
aufgestellte, gezogene, angreifende, zerstörte, gesichtete und verlorene Einheiten,
geänderte Tiles, der Wechsel des Zuges und das Ende des Spiels. Ein Byteformat für die Strecke hat `game/` nicht
— das ist Protobuf und wird an der Außengrenze von Server und Client übersetzt.

Die Armeen kommen mit dem Spielstart
([start_game.h](radish/game/include/radish/game/control/start_game.h)):
`RAD_StartGameFromFile` liest die Spielstart-Datei
([spielstart.schema.json](radish/game/schema/spielstart.schema.json)) und richtet
das Spiel ein — genau einmal: beide Spieler spielen mit, der Host zuerst, und ihre
Einheiten stehen in der Reserve. Mit der Datei kommt auch das Gelände
(`"gelaende"`): je Tile-Typ MV, CV und ob er unbegehbar ist, gepflegt im Backend
(`TerrainType`, Adminseite „Gelände“). Jedes Feld trägt danach die Werte seines Typs
(`RAD_Tile_t.terrain`); das Spiel prüft damit Wege (`RAD_GameCheckMovePath`) und
Treffer, und der Client bekommt sie mit jedem `NetTile`.

Und die Datei bringt die Karte mit (`"welt"`, optional): eine Weltdefinition wie in
einer Weltdatei. `RAD_ParseGameStart` prüft sie schon beim Lesen mit dem Weltleser
und behält ihren Text; `RAD_StartGame` ersetzt damit die Welt des Spiels, nachdem
die Spieler beigetreten sind und bevor ihre Einheiten entstehen, und meldet jedes
Feld, das sich dabei ändert. Fehlt `"welt"`, bleibt die Welt, die das Spiel schon
hat — im Server die aus `RADISH_WORLD_PATH`. Ihre Größe erfährt der Client mit der
Antwort auf seine Discover-Anfrage (Ereignis `world_size`) und passt seine Karte an.

`game/src/serialization/` liest die Weltdefinition aus JSON (Gelände, Höhen,
Größe — Format in [world.schema.json](radish/game/schema/world.schema.json)).
`json_reader` kapselt den Token-Lauf über jsmn, `world_definition` baut daraus die
Welt auf, und `world_file` liest die Datei ein. Nach außen geht davon nur
`RAD_LoadWorldFromFile` in [game.h](radish/game/include/radish/game/game.h); innen
liest der Spielstart die Karte mit demselben Leser
(`RAD_CheckWorldDefinitionJson`, `RAD_DeserializeWorldDefinitionFromJson`).
Entschieden wird dort nichts: ob ein misslungener Ladevorgang den Server anhält,
steht im Loader des Servers.

Das Einlesen liegt *in* `radish_game` und nicht in einer eigenen Bibliothek. Der
Grund ist die Kapselung des Modells: der Leser schreibt in die Welt, braucht also
ihre Struktur — und die steht hinter `game/src/include/`. Eine Bibliothek daneben
hätte diesen Pfad von außen gebraucht, und damit wäre die Grenze für alle offen
gewesen.

Die Bibliothek legt ihre öffentlichen Header unter
`<projekt>/include/radish/<modul>/` ab und gibt dieses Verzeichnis `PUBLIC` weiter;
die privaten liegen unter `game/src/include/`. Deshalb bindet man sie überall
gleich ein, egal von wo:

```c
#include <radish/game/game.h>
```

Client und Server halten es genauso, nur liegt ihr `include/` innerhalb von
`src/` und geht `PRIVATE` statt `PUBLIC` — sie sind Programme, aus denen niemand
etwas einbindet:

```c
#include <radish/view/rendering/iso_map.h>      // client/src/include/
#include <radish/server/interface/request.h>    // game-server-core/src/include/
```

### `game-server-core/`

Die Gegenseite zum Client: dasselbe `radish_game`, dazu `radish_protobuf` und statt
SDL die Zucchini-Api. `main.c` wartet in einer Schleife auf Nachrichten
(`ZUC_ApiReceive`, dann `ZUC_ApiWait` auf der Wakeup-FIFO). Ein Wakeup heißt „es
liegt etwas an“, nicht „genau eine Nachricht“ — deshalb wird der Ringpuffer erst
leergeräumt und dann gewartet. Der Name der Zucchini-Instanz ist Pflicht und das
einzige Argument (`server <name>`), passend zu `zucchini_server -n <name> -p <port>`.
Alles Weitere kommt aus der Umgebung:

| Variable | Bedeutung |
|---|---|
| `RADISH_WORLD_PATH` | Die Standardwelt: mit ihr beginnt jedes Spiel, bis der Spielstart seine Karte (`"welt"`) einrichtet; ohne sie ein Raster aus Grund, mit einer unlesbaren bricht der Server ab. Das Image bringt [assets/worlds/](radish/assets/worlds/) unter `/usr/local/share/radish/worlds/` mit und setzt `default.json` |
| `RADISH_GAME_START_PATH` | Die Spielstart-Datei, die das Django der Instanz schreibt |
| `RADISH_GAME_PID_PATH` | Hierhin schreibt der Server seine PID, sobald sein Handler für `SIGUSR1` steht |
| `RADISH_GAME_FINISHED_COMMAND` | Programm, mit dem das Ende eines Spiels gemeldet wird; fehlt es, wird nicht gemeldet |
| `RADISH_LOG_PATH` | Datei, an die das Log angehängt wird; ohne sie stdout, im Container also `docker logs`. Lässt sie sich nicht öffnen, läuft der Server mit stdout weiter |
| `RADISH_LOG_LEVEL` | Ab welcher Stufe gemeldet wird: `debug`, `info`, `warning` oder `error`; ohne sie oder bei unbekanntem Wert `info`. Mehr in [docs/logging.md](docs/logging.md) |

Darunter zwei Module mit einer scharfen Grenze: in `interface/` geht es um Bytes,
in `control/` um Bedeutung.

```
Nachricht ──►│ interface/ │──► RAD_Command_t ──►│ control/ │──► Spiel
Nachricht ◄──│            │◄── RAD_CommandResponse_t ◄──────┘
```

**`src/interface/`** ist die Außengrenze: aus einer Nachricht wird ein Kommando oder
eine Discover-Anfrage
([request.h](radish/game-server-core/src/include/radish/server/interface/request.h)),
aus einer Antwort
([response.h](radish/game-server-core/src/include/radish/server/interface/response.h))
oder einem Ereignis
([event.h](radish/game-server-core/src/include/radish/server/interface/event.h)) wieder
eine Nachricht; das gemeinsame Ergebnis steht in
[codec.h](radish/game-server-core/src/include/radish/server/interface/codec.h). Das
Modul kennt Zucchini nicht — es bekommt einen Bytebereich und schreibt in einen, ist
also ohne Shared Memory prüfbar —, und es ändert nie einen Spielzustand. Die
generierten protobuf-c-Typen bleiben in den `.c`-Dateien von `interface/`; Aufrufer sehen nur
`RAD_Command_t` und `RAD_CommandResponse_t` aus `game/`. Daneben liegt
[game_report.h](radish/game-server-core/src/include/radish/server/interface/game_report.h),
das das Spielende über `RADISH_GAME_FINISHED_COMMAND` meldet.

**`src/control/`**
([execute.h](radish/game-server-core/src/include/radish/server/control/execute.h))
entscheidet, was mit einem Kommando geschieht, und ist die einzige Stelle im Server,
die entscheidet, ob es gilt. `RAD_ControlExecuteCommand` bekommt das Kommando
**const** — es ist der Anlass, nicht der Zustand — und gibt die fertige Antwort
zurück, mit dem Ergebnis in `value` und dem Kommando als genauer Kopie. Zwei
Schritte, in dieser Reihenfolge: **erst darf-er-das, dann geht-das.** Geprüft wird,
ob der Absender mitspielt, ob er am Zug ist und ob die Figur, die das Kommando
anfasst, ihm gehört; bei Ziehen und Angreifen dazu, ob die Einheit das in diesem Zug
noch darf. Danach geht das Kommando über `RAD_GameExecuteCommand` ins Spiel — der
Server kennt dafür keine Kommandoart mehr.

Die Teilnehmerliste gehört dem Spiel
([turn.h](radish/game/src/include/radish/game/model/turn/turn.h)), nicht dem
Server. `RAD_ControlAddUser`, `RAD_ControlBindUserUnit` und ihre Gegenstücke
reichen nur durch, bleiben aber der Weg von außen, damit an einer Stelle
entschieden wird, wer mitspielt und wem was gehört.

Daneben liegt in `control/` der Loader
([loader.h](radish/game-server-core/src/include/radish/server/control/loader.h)) —
woher das Spiel kommt, an dem der Server arbeitet. `RAD_ControlCreateGame` legt ein
leeres Spiel an und lädt, wenn ein Pfad dasteht, die Weltdefinition;
`RAD_ControlResetGame` legt es vor jedem neuen Spielstart neu an. Der Event-Manager,
an dem das Spiel hängt, gehört dabei dem Loader und wird mit dem Spiel abgebaut.
`message_timing.c` misst, wie lange der Server für eine Nachricht braucht.

> **Wer sendet, spielt mit.** Ein Beitritt ist im Protokoll nicht vorgesehen, und
> eine getrennte Verbindung meldet Zucchini dem Server nicht. Deshalb ruft
> `handle_message` ([main.c](radish/game-server-core/src/main.c)) für jedes
> eingehende Kommando `RAD_ControlAddUser`, und `RAD_ControlRemoveUser` hat keinen
> Aufrufer. Die Antwort auf ein Kommando geht nur an den Absender — sie trägt seine
> Sequenznummer. Was sich am Spiel geändert hat, ist vorher schon als Ereignis an
> jeden gegangen, der es sehen darf. Auf eine Nachricht, die weder Kommando noch
> Discover-Anfrage ist, geht nichts zurück.

### `client/`

Das Wasm-Programm: [main.c](radish/client/src/main.c) und darunter vier Schichten.

- **`src/io/`** — die Verbindung: der Codec (`net_codec.c`, als einzige Datei mit
  protobuf-c), der Posteingang, je Ereignis ein Handler unter `net_event_handler/`
  und je Anfrage eine Datei unter `net_request/`.
- **`src/model/`** — was der Client von der Welt weiß: ein Abbild, keine
  Simulation. Gefüllt wird es aus dem, was der Server schickt; ob ein Zug geht,
  entscheidet der Server.
- **`src/control/`** — aus Eingaben werden Kommandos (Aufstellen, Ziehen,
  Angreifen, Zug beenden). Ausgeführt wird erst, was der Server bestätigt.
- **`src/view/`** — zeichnet mit SDL2 auf ein Canvas. Die Typen tragen dort das
  Präfix `RAD_Iso*` (`RAD_IsoMap_t`, `RAD_IsoObject_t`) und sind bewusst von den
  Modelltypen getrennt.

Zwei Regeln rechnet der Client nach, damit die Anzeige zum Server passt: die Sicht
(`control/visibility.c`, der Nebel) spiegelt `game/src/control/visibility.c`, die
Sichtlinie beim Angriff (`control/line_of_sight.c`) spiegelt `attack_unit.c` —
**wer die eine Seite ändert, ändert die andere mit.** Die Zielwahl
(`control/attack_target.c`) setzt beide zusammen wie
`RAD_GameCheckAttack`: angegriffen wird nur ein Feld, das man sieht (nicht im
Nebel), und ohne Sichtlinie der Einheit feuert nur eine indirekte Waffe -- eine
andere eigene Einheit sieht dann das Ziel (Beobachter).
Die Werte des Geländes (`control/terrain.c`) führt der Client dagegen nicht
selbst; sie kommen mit jedem Feld vom Server.

## Bauen

Beide Builds brauchen die Klone neben `radish/` (siehe
[Externe Abhängigkeiten](#externe-abhängigkeiten)) und auf dem Host `protoc` und
`protoc-gen-c`, die aus `radish/protobuf/*.proto` den C-Code erzeugen — auch unter
Emscripten werden sie im `PATH` des Hosts gesucht:

```bash
brew install protobuf protobuf-c
```

Der Client wird mit der Emscripten-Toolchain übersetzt:

```bash
source emsdk/emsdk_env.sh && emcmake cmake -S radish -B radish/build && cmake --build radish/build --target client
```

Das Ergebnis landet als `client.js` und `client.wasm` direkt in `radish/web/`, die
Schrift mit Hash im Namen samt `manifest.json` in `radish/web/assets/` (Ziel
`client_assets`, [publish_assets.cmake](radish/client/publish_assets.cmake)). Das
gilt für jedes Build-Verzeichnis, auch eines außerhalb des Repositorys: der Pfad
steht fest im Ziel. Zusätzlich kopiert der Build die `compile_commands.json` nach
`radish/`, damit clangd im Editor die SDL2-Header findet.

Ohne Emscripten baut dasselbe Projekt die Bibliotheken, den Server und die Tests;
der Client wird übersprungen statt den Build abzubrechen:

```bash
cmake -S radish -B build-host && cmake --build build-host
```

Das Ergebnis liegt als `build-host/game-server-core/server` im Build-Verzeichnis. Zu
diesem Build gehören auch `zucchini_utils` und `zucchini_api` — sie werden aus dem
Klon neben dem Projekt mitübersetzt. Fehlt ein Klon, bricht CMake mit einer
entsprechenden Meldung ab. Wer nur den Server braucht (wie das Image), schaltet die
Tests mit `-DRAD_BUILD_TESTS=OFF` ab und braucht dann auch keinen `Unity/`-Klon.

Dieser Build kopiert die `compile_commands.json` bewusst *nicht* nach `radish/` —
sonst stünden dort Einträge ohne die SDL2- und Emscripten-Suchpfade, und clangd
fände die Header des Clients nicht mehr.

SDL2 und SDL_image kommen nicht als Emscripten-Ports (`-sUSE_SDL=2`), sondern
werden aus den Klonen `SDL/` und `SDL_image/` neben dem Projekt mitübersetzt —
abgespeckt auf das, was der Client braucht: kein Audio, kein Joystick, kein
Software-Renderer (`SDL_LEAN_AND_MEAN`), PNG über stb_image statt libpng und
zlib. Das hält `client.wasm` bei rund 390 KB statt rund 1 MB; die Einzelheiten
stehen in [radish/cmake/sdl2.cmake](radish/cmake/sdl2.cmake). Deshalb müssen
alle Bilder unter `radish/assets/` und alle PNGs der Einheiten-, Gelände- und
Effektbilder in der Datenbank RGBA-PNGs sein: Andere Pixelformate kann
SDL ohne die Blitter nicht mehr in Texturen umwandeln, `IMG_LoadTexture`
scheitert dann beim Start. Text zeichnet der Client ohne
SDL_ttf aus einem Bitmap-Atlas (`radish/assets/fonts/michroma/michroma_32.fnt`
samt PNG, siehe `radish/client/src/view/rendering/bitmap_font.c`).

## Testen

Die Tests der C-Teile gehören zum Host-Build: es sind Programme, die auf der
Maschine laufen und deren Rückgabewert CTest liest. Unter Emscripten werden sie
nicht gebaut — dort gäbe es nichts auszuführen. Backend, game-server und Frontend
haben eigene Tests, siehe ihre READMEs; die CI
([.github/workflows/ci.yml](.github/workflows/ci.yml)) fährt alle bei jedem Push.

```bash
cmake -S radish -B build-host && cmake --build build-host
ctest --test-dir build-host
```

| Test | prüft |
|---|---|
| `logging` | das Log: Zeilenformat, Stufen, Correlation-Id, Datei und Kürzen langer Zeilen |
| `game` | die Fassade des Spielmoduls: Kommandos, Mitspieler, Zug, Ereignisse, Sieg |
| `model` | Welt, Zug, Einheitenpool, Reserve und Spieler — den Spielzustand selbst |
| `control_events` | den Event-Manager: abonnieren und veröffentlichen |
| `control_move_unit` | das Ziehen |
| `control_start_game` | das Lesen der Spielstart-Datei samt Karte und das Einrichten des Spiels darauf |
| `control_dice` | die Würfel |
| `control_visibility` | die Sicht: welche Felder und Einheiten ein Spieler sieht |
| `server_control` | Spielstart, Aufstellen, Zurücksetzen und Zeitmessung über die Steuerung des Servers |
| `server_interface` | die Nachrichten des Servers und die Meldung des Spielendes |
| `client` | die SDL-freien Teile des Clients: die Leser der `sprite.json`, `tile.json` und `effect.json` und die Animationen der Figuren |
| `schema_*` | die JSON-Schemas (Welt, Spielstart, Bilddateien) gegen ihre Beispiele unter `test/schema/` |

Die Schema-Tests brauchen `check-jsonschema` (`pip install check-jsonschema==0.40.0`);
fehlt es, entfallen sie still.

Schlägt etwas fehl, zeigt CTest von sich aus nur den Namen; die Ausgabe von Unity
bekommt man mit:

```bash
ctest --test-dir build-host --output-on-failure
```

Ein einzelner Test läuft über seinen Namen — `-R` ist ein regulärer Ausdruck:

```bash
ctest --test-dir build-host -R model
```

Ein Testprogramm lässt sich auch direkt starten, dann steht jede Testfunktion mit
Datei und Zeile da:

```bash
./build-host/game/test/model/test_model
```

### Aufbau der Tests

`radish/game/test/` spiegelt `radish/game/src/`: zu jedem Modulverzeichnis dort
gehört eines hier, und darin entsteht genau ein Programm. Wer eine Quelle ändert,
weiß ohne Suchen, wo ihre Tests stehen.

Die Tests bekommen den privaten Suchpfad des Moduls (`radish/game/src/include/`)
ausdrücklich mit. Das hebt die Grenze nicht auf, sondern zieht sie: ein Test ist
kein Aufrufer von außen, er gehört zum Modul — und ohne den Pfad ließe sich die
halbe Spiellogik nicht prüfen, weil `RAD_Turn_t` und `RAD_World_t` unvollständig
blieben.

Als Testrahmen dient [Unity](https://github.com/ThrowTheSwitch/Unity), ohne
seinen Ruby-Generator: die `main.c` je Verzeichnis zählt die Testfunktionen von
Hand auf, und `setUp`/`tearDown` stehen dort, weil Unity sie je Programm genau
einmal erwartet. Eine neue Testfunktion braucht deshalb ihren Prototyp und ein
`RUN_TEST` in dieser `main.c`. Ein neues Testverzeichnis ist ein `add_subdirectory`
in [radish/game/test/CMakeLists.txt](radish/game/test/CMakeLists.txt) und darin eine
Zeile:

```cmake
rad_add_game_test(model main.c test_turn.c test_world.c)
```

Server und Client haben keine Bibliothek: ihre Tests
(`radish/game-server-core/test/`, `radish/client/test/`) übersetzen die Quellen, die
sie prüfen, direkt mit. Braucht ein Test dort eine neue Quelldatei, gehört sie
auch ins Testziel.

## Starten

```bash
docker compose up --build
```

Danach ist alles unter <http://localhost:8000> erreichbar: Login,
Spielübersicht und Spielansicht (`radish/frontend/`) ebenso wie der
Wasm-Client (`radish/web/`, unter `/wasm/`) werden direkt vom
Django-Backend mit ausgeliefert (siehe `radish/backend/web/`) — kein
eigener nginx-Container mehr davor.

| Dienst | Port | Aufgabe |
|---|---|---|
| `backend` | 8000 → 8000 | Django: liefert `radish/frontend/` unter `/`, `radish/web/` unter `/wasm/` und die Matchmaking-API unter `/api/` |
| `game-server` | 127.0.0.1:8090 → 8000, 9999–10002/udp | vier Instanzen aus Zucchini an der UDP-Strecke und dem Spielserver daran, je ein Port, dazu ihr Django (siehe [Das game-server-Image](#das-game-server-image)) |
| `backend-db` | 5433 → 5432 | Postgres des Backends (siehe [Datenbank](#datenbank)) |
| `backend-migrate` | — | bringt das Schema auf Stand und endet; Inhalte lädt er nicht (siehe [Startdaten](#startdaten)) |
| `keycloak` | 8081 → 8080 | Login, Rollen und Tokens für Spieler, Admins und Spielserver |
| `keycloak-db` | — | Postgres von Keycloak, getrennt von `backend-db` |
| `keycloak-config` | — | gleicht den Realm mit `docker/keycloak/realm-radish.json` ab und endet, vor `backend` und `game-server`; Testkonten bekommen dabei ihr Passwort aus der Datei zurück ([ADR 1](docs/adrs/adr_1_keycloak-realm-abgleich-beim-start.md)) |

Das `backend`-Image baut beides selbst: den Wasm-Client in einem eigenen
Emscripten-Stage (`emscripten/emsdk`, dieselbe Version wie `emsdk/`) und
`radish/frontend/` in einem Node-Stage (siehe
[radish/frontend/README.md](radish/frontend/README.md)). Ein lokaler
Emscripten-Build oder ein `npm install` auf dem Host ist dafür nicht nötig; ein
lokal gebautes `radish/web/client.*` geht nicht ins Image. Der erste Bau lädt das
Emscripten-Image (rund 750 MB), danach liegt es im Layer-Cache. SDL2 und
SDL_image übersetzt der Client-Build jedes Mal mit.

### Datenbank

Das Backend ändert das Schema seiner Datenbank nicht selbst. Das erledigt vorher
ein eigener, kurzlebiger Dienst, und jeder der drei Beteiligten meldet sich mit
einem eigenen Benutzer an:

1. **`backend-db`** legt beim ersten Start, also nur auf einem leeren Volume,
   zwei Benutzer an ([01-roles.sql](docker/backend-db/init/01-roles.sql)):
   `radish_owner` besitzt die Datenbank und darf das Schema ändern,
   `radish_app` darf nur Daten lesen und schreiben. Der `POSTGRES_USER`
   `radish` bleibt Admin, nur für lokale Entwicklung und Tests.
2. **`backend-migrate`** startet, sobald die Datenbank bereit ist, als
   `radish_owner`. Er führt `migrate` aus und endet
   ([entrypoint.sh](docker/backend-migrate/entrypoint.sh)); Inhalte lädt er
   nicht (siehe „Startdaten“ unten). Das Image enthält nur, was dafür nötig ist:
   Models, Migrationen und eigene Settings
   ([settings_migrate.py](radish/backend/config/settings_migrate.py)).
   Es bringt weder Frontend noch Wasm-Client noch die Views mit.
3. **`backend`** startet erst, wenn der Migrator erfolgreich beendet ist, und
   meldet sich als `radish_app` an. Beim Start prüft es nur mit
   `migrate --check`, dass keine Migration fehlt, und bricht sonst ab
   ([entrypoint.sh](docker/backend/entrypoint.sh)).

Die Passwörter in [docker-compose.yaml](docker-compose.yaml) sind Werte für die
lokale Entwicklung. Produktiv müssen sie durch eigene ersetzt werden, und zwar
paarweise: `RADISH_DB_OWNER_PASSWORD` bei `backend-db` zu `RADISH_DB_PASSWORD`
bei `backend-migrate`, `RADISH_DB_APP_PASSWORD` zu dem bei `backend`. Weil das
Init-Skript nur auf einem leeren Volume läuft, wirkt eine Änderung daran erst
nach `docker compose down -v`. Das löscht auch Keycloaks Datenbank.

#### Migrationen

Die Migrationen in `radish/backend/api/migrations/` enthalten nur das Schema,
keine Datensätze. Eine neue entsteht wie gewohnt aus den Models und wird beim
nächsten `docker compose up --build` vom Migrator eingespielt:

```bash
cd radish/backend
python manage.py makemigrations api
```

#### Startdaten

Laden und Dumpen der Startdaten sind Aufgaben eines Admins und passieren nur
von Hand: weder Migrator noch Backend tun es beim Start, und der Dump liegt in
keinem Image (`.dockerignore`).

Was in einer neuen Datenbank stehen soll, liegt als SQL-Dump in
`seed.sql` in der Wurzel des Repositorys (`pg_dump
--data-only`, nur Daten, kein Schema): nur die Kataloge, die ein Admin pflegt,
also Spezies, Einheitentypen mit ihren Profilen, Waffen, Ausrüstung, Gelände mit
seinen Bildern, die Einheitenbilder, die Effekte (die PNGs als `bytea`), die
Karten mit ihren Feldern, die Lizenzen der Seite `/lizenzen` und die Topics und die Regelseite des Forums.
Benutzer, Spieler, Armeen, Spiele, die Threads und Posts des Forums und Spielserver-Instanzen entstehen im Betrieb und stehen nicht darin.
Das Schema kommt weiter aus den Migrationen.

Der Dump liegt **nicht im Repo**: `.gitignore` schließt `seed.sql` (und alle
anderen `.sql`-Dateien) aus. Wer eine neue Umgebung aufsetzt, schreibt ihn aus
einer gepflegten Datenbank (siehe unten) oder bekommt ihn von jemandem, der eine
hat, und legt ihn als `seed.sql` in die Wurzel des Repositorys.

**Neue Umgebung:** Nach dem ersten `docker compose up` ist die Datenbank leer.
Bis die Startdaten geladen sind, fehlen unter anderem die Geländetypen, die
Einheitenbilder und die Karten, und jeder Spielstart scheitert — ohne Karte lässt
sich in der Lobby keine wählen und also kein Spiel starten. Geladen wird einmal von Hand,
aus `radish/backend/` mit einer Python-Umgebung aus
[requirements-migrate.txt](radish/backend/requirements-migrate.txt), gegen
`backend-db` auf localhost:5433 (andere Datenbank über `RADISH_DB_*` wie in
[database.py](radish/backend/config/database.py)):

```bash
DJANGO_SETTINGS_MODULE=config.settings_migrate python manage.py seed
```

[seed.py](radish/backend/api/management/commands/seed.py) lädt nur in leere
Tabellen: hat eine davon schon Zeilen, bricht es ab, ohne etwas zu schreiben.
Ein SQL-Dump fügt Zeilen ein, statt sie zu überschreiben, und Armeen verweisen
auf die Kataloge; wer eine Datenbank neu befüllen will, legt sie neu an
(`docker compose down -v`, das löscht auch Keycloaks Datenbank).

Die Einheitenbilder gibt es nur in der Datenbank: der Client-Build bringt keine
mit, das Backend liefert sie über das Asset-Manifest aus
([sprite_views.py](radish/backend/web/interfaces/sprite_views.py)). Eine schon
gepflegte Datenbank, die noch gar keine Einheitenbilder hat, bekommt die aus dem
Dump, ohne die übrigen Kataloge anzufassen, so (aus `radish/backend/`, gegen
`backend-db`):

```bash
DJANGO_SETTINGS_MODULE=config.settings_migrate python manage.py seed --table api_unitsprite --table api_unitspriteimage --table api_unitspriteatlas
```

Dasselbe gilt für die Geländebilder: Bild und Dekorationen je Tile-Typ, im
Client als `assets/tiles/<typ>/tile.json` mit ihren PNGs
([tile.schema.json](radish/client/schema/tile.schema.json)). Eine gepflegte
Datenbank ohne Geländebilder bekommt sie so:

```bash
DJANGO_SETTINGS_MODULE=config.settings_migrate python manage.py seed --table api_terrainimage --table api_terraindecor
```

Und für die Effekte, etwa die Explosionen: je Richtung eine Folge in einem
Atlas, im Client als `assets/effects/<schlüssel>/effect.json` mit ihren PNGs
([effect.schema.json](radish/client/schema/effect.schema.json)). Der Client
nimmt jeden vollständigen Effekt, den das Manifest nennt, und wählt je Angriff
zufällig eine Explosion:

```bash
DJANGO_SETTINGS_MODULE=config.settings_migrate python manage.py seed --table api_effect --table api_effectimage --table api_effectatlas
```

Und für die Karten, auf denen gespielt wird: je Karte ihre Größe und je Feld Typ,
Höhe und ob es ein Siegfeld ist:

```bash
DJANGO_SETTINGS_MODULE=config.settings_migrate python manage.py seed --table api_gamemap --table api_gamemaptile
```

Und für die Topics des Forums, ohne Threads und Posts:

```bash
DJANGO_SETTINGS_MODULE=config.settings_migrate python manage.py seed --table forum_topic
```

Und für die Regelseite des Forums, also Regeln, Konsequenzen und den Text darüber:

```bash
DJANGO_SETTINGS_MODULE=config.settings_migrate python manage.py seed --table forum_rule --table forum_consequence --table forum_rules_intro
```

Läuft das Backend dabei schon, danach neu starten: Es hält selten geänderte Seiten im
Speicher und merkt nicht, was `seed` schreibt.

```bash
docker compose restart backend
```

`--table` lädt nur diese Tabellen samt ihren Sequenzen, und auch nur, wenn sie
alle leer sind. Einzelne Bilder lassen sich im Adminbereich unter
„Einheitenbilder“ hochladen, die Geländebilder unter „Gelände“ → „Aussehen“, die
Effekte unter „Effekte“; Karten entstehen im Editor unter „Karten“.

Nach dem Pflegen der Kataloge wird der Dump aus der laufenden `backend-db` neu
geschrieben und geprüft; committet wird er nicht. Testeinträge vorher löschen: Lizenzen und
Topics sind in jeder neuen Umgebung sichtbar, die Lizenzen auch ohne Anmeldung. `pg_dump` läuft dabei im Container
(`docker compose exec`), lokal braucht es weder Python noch Postgres-Werkzeuge:

```bash
scripts/db-dump-seed.sh
```

Das Skript ([db-dump-seed.sh](scripts/db-dump-seed.sh)) nennt die
Katalog-Tabellen ausdrücklich. Eine neue kommt also erst in den Dump, wenn sie
dort eingetragen ist. Weil der Dump nur Daten enthält, muss er nach jeder
Migration, die eine Katalog-Tabelle ändert, neu geschrieben werden. Gleiche Daten
ergeben dieselbe Datei; die Zeilen mit den PNGs sind allerdings mehrere MB lang.

### Das game-server-Image

`game-server` hält mehrere Prozesse in einem Container, und das aus einem Grund:
`zucchini_server` und der Spielserver reden über Shared Memory und eine FIFO,
nicht über das Netz — getrennte Container gäbe das nicht her. Je Instanz startet
der [Einstiegspunkt](docker/game-server/game-instance-entrypoint.sh) Zucchini mit
leerer Whitelist und dann den Spielserver (im Image `radish_server`) und meldet die
Instanz beim Backend an ([register_instance.py](docker/game-server/register_instance.py)).
Vier solcher Paare, `game-instance-1` bis `-4` auf den UDP-Ports 9999 bis 10002,
und das Django der Instanzen hält [supervisord](docker/game-server/supervisord.conf)
am Leben. Die Codes der Spieler trägt erst dieses Django beim Spielstart über den
Admin-Client von Zucchini ein und beim Abbruch wieder aus
([whitelist.py](radish/game-server/instances/domain/whitelist.py)). Ohne Eintrag
verwirft Zucchini jedes Paket, denn mit dem Code merkt es sich auch, wohin die
Antwort geht.

Gebaut wird [aus dem Quelltext](docker/game-server/Dockerfile), mit der Wurzel des
Repositorys als Kontext: das Image braucht die C-Teile aus `radish/` zusammen mit
`jsmn/`, `zucchini/` und `protobuf-c/`. Ebenso bauen das `backend`-Image den
Wasm-Client und das Frontend aus dem Quelltext mit. Was nicht in den Kontext gehört,
steht in [.dockerignore](.dockerignore) — ohne die gingen die 2,1 GB aus `emsdk/`
mit.

Nur die Spielinstanzen, ohne Browser:

```bash
docker compose up --build game-server
```

Zum Prüfen braucht es ein UDP-Paket aus acht Byte Code (big endian, einer aus der
Whitelist), acht Byte Spieler-Id und einer `NetUserRequest` dahinter
([message.proto](radish/protobuf/message.proto)) — etwa ein `NetDeployCommand`
([command.proto](radish/protobuf/command.proto)), das eine Einheit aus der Reserve
aufstellt. Zurück kommt eine `NetServerMessage` mit einer `NetCommandResponse`:
dem Kommando, `success` und dem Grund als Text. Eine Discover-Anfrage beantwortet
der Server mit Ereignissen. Alles andere wird verworfen und nur geloggt.

### Auf einem Server

Für einen öffentlich erreichbaren Server gibt es eine eigene Compose-Datei unter
`deploy/`: fertige Images aus ghcr.io, HTTPS über Caddy, Keycloak im
Produktionsmodus mit einem Realm ohne Testkonten, Passwörter in einer `.env`. Die
Anleitung steht in [deploy/README.md](deploy/README.md).

## Im Frontend arbeiten (mit Claude Code)

Aufgaben im Angular-Frontend laufen in fester Reihenfolge: erst Plan, dann Freigabe,
dann Umsetzung. Gestartet wird mit

```text
/frontend-aufgabe <aufgabe>
```

1. **Plan:** Der Frontendarchitekt ([Skill](.claude/skills/frontend-architekt/SKILL.md))
   liest Code und ADRs, ändert aber nichts. Er legt einen Plan unter
   `radish/frontend/tmp/architektur/` ab (nicht eingecheckt), mit
   `Status: Entwurf`, Optionen samt Empfehlung, Fragen an das Backend und
   Umsetzungsschritten.
2. **Freigabe:** Der Nutzer trifft die offenen Entscheidungen. Erst nach seinem
   ausdrücklichen Ja steht der Plan auf `Status: Freigegeben`.
3. **Umsetzung:** Der Frontendentwickler
   ([Skill](.claude/skills/angular-frontend/SKILL.md)) setzt je einen Schritt um, prüft
   ihn mit Tests, `ng lint`, `ng build` und `lizard`, hakt ihn im Plan ab und wartet auf
   den Nutzer. Nach dem letzten Schritt steht der Plan auf `Umgesetzt`.

Ohne freigegebenen Plan ändert der Entwickler nichts, außer der Nutzer sagt ausdrücklich,
dass eine Änderung ohne Plan gemacht werden soll. Eine angehaltene Aufgabe geht mit
`/frontend-aufgabe radish/frontend/tmp/architektur/<plan>.md` weiter; mit
`/frontend-aufgabe <plan> <was fehlt>` (oder dem Hinweis in der laufenden Sitzung) geht
sie zurück zum Architekten, der den Plan ergänzt und neu freigeben lässt. Entscheidungen, die
über eine Aufgabe hinaus gelten, hält der Architekt nach Rücksprache als ADR unter
[docs/adrs/](docs/adrs/) fest.

Vor dem Merge prüft der Frontend-Reviewer ([Skill](.claude/skills/frontend-reviewer/SKILL.md))
einen PR, z.B. mit „Review PR 31“: Architektur, Coding-Stil, statische Analyse (führt
`ng lint`, `ng test`, `ng build` und `lizard` selbst aus), ob die Tests wenige, aber
aussagekräftige sind, und ob Geheimnisse im Diff stehen. Er arbeitet in einem eigenen
Worktree, ändert nichts und schreibt nur auf GitHub, wenn man es ihm sagt.

## Externe Abhängigkeiten

Diese Verzeichnisse gehören nicht ins Repository und sind in der
[.gitignore](.gitignore) ausgenommen; sie müssen vor dem ersten Bauen daneben
liegen. Alle außer `emsdk/` holt [fetch-deps.sh](scripts/fetch-deps.sh) auf genau
die Stände, mit denen gebaut wird — dort steht auch, wer welche braucht:

```bash
scripts/fetch-deps.sh                      # alle
scripts/fetch-deps.sh jsmn zucchini protobuf-c Unity   # nur für den Host-Build mit Tests
```

| Verzeichnis | Was | Woher |
|---|---|---|
| `emsdk/` | Emscripten-SDK für den Wasm-Build, Version 7.0.5 | <https://github.com/emscripten-core/emsdk> |
| `jsmn/` | JSON-Tokenizer, ein Header, MIT | <https://github.com/zserge/jsmn> |
| `zucchini/` | UDP-Backend, eigenes Projekt | <https://github.com/Philipp-Co/zucchini> |
| `protobuf-c/` | Protobuf-Laufzeit für C, Tag `v1.5.2`, BSD-Lizenz | <https://github.com/protobuf-c/protobuf-c> |
| `Unity/` | Testrahmen für die Unit-Tests, Tag `v2.7.0`, MIT | <https://github.com/ThrowTheSwitch/Unity> |
| `SDL/` | SDL2, Tag `release-2.32.10`, zlib-Lizenz | <https://github.com/libsdl-org/SDL> |
| `SDL_image/` | SDL_image, Tag `release-2.8.12`, zlib-Lizenz | <https://github.com/libsdl-org/SDL_image> |

`jsmn` wird nicht kopiert, sondern aus dem Klon eingebunden — die Suche und das
zugehörige CMake-Target stehen in [radish/cmake/jsmn.cmake](radish/cmake/jsmn.cmake).
Fehlt der Klon, bricht CMake mit einer entsprechenden Meldung ab, statt später
über einen fehlenden Header zu stolpern. Wer ihn woanders liegen hat, setzt
`-DJSMN_INCLUDE_DIR=<pfad>`.

`SDL` und `SDL_image` ebenso, nur für den Wasm-Build
([radish/cmake/sdl2.cmake](radish/cmake/sdl2.cmake)); andere Orte über
`-DSDL2_DIR_SOURCE=<pfad>` und `-DSDL2_IMAGE_DIR_SOURCE=<pfad>`:

```bash
git clone --depth 1 --branch release-2.32.10 https://github.com/libsdl-org/SDL.git SDL
```

```bash
git clone --depth 1 --branch release-2.8.12 https://github.com/libsdl-org/SDL_image.git SDL_image
```

`zucchini` genauso, seit es den Server gibt: es ist nicht mehr nur zur Laufzeit
nötig, sondern beim Bauen. Aus dem Klon werden zwei Bibliotheken mitübersetzt,
`zucchini_utils` und `zucchini_api` — nicht sein Dachprojekt, das würde Server,
Admin-Client und Testwerkzeuge mitziehen. Das steht in
[radish/cmake/zucchini.cmake](radish/cmake/zucchini.cmake); ein anderer Ort geht
über `-DZUCCHINI_DIR=<pfad>`. Eingebunden wird die Datei nur im Host-Build: unter
Emscripten ließe sich `zucchini_api` nicht übersetzen, und ein Wasm-Build soll
nicht an einem fehlenden `zucchini/` scheitern.

`Unity` ebenso, und aus demselben Grund nur im Host-Build. Aus dem Klon wird eine
einzige Übersetzungseinheit mitgebaut (`src/unity.c`) — nicht sein Dachprojekt,
das brächte Versionsableitung und Install-Regeln mit, die dieser Build nicht
braucht. Das steht in [radish/cmake/unity.cmake](radish/cmake/unity.cmake); ein
anderer Ort geht über `-DUNITY_DIR=<pfad>`. Beachte das große U im
Verzeichnisnamen.

`protobuf-c` genauso, für beide Builds: aus dem Klon wird nur die Laufzeit
(`protobuf-c/protobuf-c.c`) als eigenes Ziel mitübersetzt
([radish/cmake/protobuf-c.cmake](radish/cmake/protobuf-c.cmake)); ein anderer Ort
geht über `-DPROTOBUF_C_DIR=<pfad>`. Die Werkzeuge `protoc` und `protoc-gen-c`
kommen dagegen vom Host (siehe [Bauen](#bauen)).

### Versionen

Jede externe Abhängigkeit hat eine feste Version, nicht nur diese Klone
([ADR 10](docs/adrs/adr_10_abhaengigkeiten-fest-anpinnen.md)). Neue Versionen kommen
deshalb nie von selbst, auch keine Sicherheitsupdates: Angehoben wird von Hand, und zwar
an allen Stellen zugleich.

| Was | Wo die Version steht |
|---|---|
| Python-Pakete, Backend | `radish/backend/requirements.txt`, `requirements-migrate.txt`, `requirements-dev.txt` |
| Python-Pakete, game-server | `radish/game-server/requirements.txt`, `requirements-dev.txt`; gemeinsame Pakete wie im Backend |
| npm-Pakete | `radish/frontend/package.json` und `package-lock.json` |
| Python | `docker/{backend,backend-migrate,game-server}/Dockerfile`, `.github/workflows/ci.yml` |
| Node | `docker/backend/Dockerfile`, `.github/workflows/ci.yml` |
| Emscripten | `docker/backend/Dockerfile`, `.github/workflows/ci.yml`, die Tabelle oben und das eigene `emsdk/` |
| Postgres | `docker-compose.yaml` (zweimal), `deploy/docker-compose.yaml`, `.github/workflows/ci.yml` |
| Caddy | `deploy/docker-compose.yaml` |
| Alpine | `docker/game-server/Dockerfile`, `docker/keycloak/Dockerfile` |
| Keycloak und `keycloak-config-cli`, immer zusammen | `docker/keycloak/Dockerfile` und `docker-compose.yaml`, jeweils mit Digest |
| C-Bibliotheken | `scripts/fetch-deps.sh` und die Tabelle oben; SDL und SDL_image auch in `radish/cmake/sdl2.cmake` |
| GitHub-Actions, `check-jsonschema` | `.github/workflows/ci.yml`; `check-jsonschema` auch unter [Testen](#testen) |

Was es Neues gibt und welche Pakete bekannte Lücken haben, zeigen diese Befehle.
`pip-audit` gehört in eine eigene venv, nicht in die des Projekts:

```bash
pip-audit -r radish/backend/requirements.txt --no-deps
```

```bash
pip-audit -r radish/game-server/requirements.txt --no-deps
```

```bash
pip list --outdated                 # in der venv des Backends bzw. game-servers
```

```bash
npm --prefix radish/frontend outdated
```

```bash
npm --prefix radish/frontend audit --omit=dev
```

Für Images und Actions stehen die Versionen auf Docker Hub bzw. auf der Release-Seite
der Action.

Beim Anheben zu beachten:

- **Django** bleibt auf 5.2, der Version mit Langzeitpflege. `django-stubs`,
  `djangorestframework-stubs` und `mypy` hängen daran (`requirements-dev.txt`).
- **Python-Pakete** bringen andere mit, und auch die stehen mit Version in der Datei. Wie
  man sie findet, steht in [radish/backend/README.md](radish/backend/README.md),
  Abschnitt „Lokal einrichten“.
- **Postgres** nur innerhalb von 16. Eine neue Hauptversion liest die vorhandenen Daten
  nicht, die Datenbank müsste umziehen.
- **C-Bibliotheken:** `fetch-deps.sh` überspringt, was schon daliegt. Nach einem neuen
  Commit den alten Klon löschen und das Skript noch einmal aufrufen.
- **Emscripten:** das eigene `emsdk/` auf dieselbe Version bringen, in `emsdk/` mit
  `git pull`, `./emsdk install 7.0.5` und `./emsdk activate 7.0.5`.

Danach laufen die Prüfungen der betroffenen Unterprojekte, und die Images bauen.
