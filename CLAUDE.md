# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Sprache und Konventionen

Das Projekt ist durchgehend deutsch: Kommentare, Docstrings, READMEs, Commit-Messages
(kurz, Imperativ mit Punkt, z.B. „Schriftarten anpassen.“) und auch die Namen der
Testfunktionen (`test_world_faengt_leer_an`). Neuer Code folgt dem.

Umgebungsvariablen, die unser eigener Code liest (Python, C, Shell, Init-SQL,
Realm-Platzhalter), beginnen mit `RADISH_`, z.B. `RADISH_DB_HOST`,
`RADISH_KEYCLOAK_BASE_URL`, `RADISH_SECRET_KEY`. Ohne Präfix bleiben nur Variablen
fremder Software: `POSTGRES_*`, `KC_*` (Keycloak), `KEYCLOAK_*` (`keycloak-config-cli`),
`DJANGO_SETTINGS_MODULE`, `PYTHON*`. Die Django-Settings selbst (`settings.KEYCLOAK_BASE_URL`)
heißen weiter ohne Präfix.

Die ausführliche Begründung der Architektur steht in der Root-`README.md` und den
Header-Kommentaren. Im Zweifel gelten die `CMakeLists.txt`, die Header-Kommentare und
`.github/workflows/ci.yml`.

## Komponenten

Jedes Unterprojekt hat eine eigene `CLAUDE.md` mit Befehlen, Aufbau und Regeln; diese
Datei hier beschreibt nur, was über die Grenzen geht.

| Pfad | Was |
|---|---|
| `radish/logging/` | `radish_logging`, statische C-Bibliothek: das Log (eine Zeile je Meldung, Datei oder stdout); libc und POSIX. Beschreibung in `docs/logging.md` |
| `radish/game/` | `radish_game`, statische C-Bibliothek mit der Spiellogik, ohne Umgebungsabhängigkeiten außer `radish_logging` |
| `radish/game-server-core/` | Host-Programm `server` (im Image `radish_server`): hält ein Spiel, hängt über die Zucchini-Api am Netz |
| `radish/client/` | Wasm-Programm `client` (Emscripten + SDL2): isometrische Darstellung im Browser |
| `radish/protobuf/` | `*.proto` → `radish_protobuf`; die einzige Schnittstelle zwischen Client und Server |
| `radish/backend/` | Django + Channels: Matchmaking, Armeen, Katalog, Keycloak-Auth, WebSocket-Brücke; liefert Frontend (`/`) und Wasm-Client (`/wasm/`) aus |
| `radish/game-server/` | Django-App `instances` im game-server-Container: setzt Spiele der lokalen Instanzen auf und bricht sie ab |
| `radish/frontend/` | Angular 20 (zonenlos, Signals), wird vom Backend ausgeliefert |
| `docs/` | Beschreibungen über die Unterprojekte hinweg: `logging.md` (Format, Stufen, Einstellen, Correlation-Id, Melden im Code). Ändert sich das Log oder wie es benutzt wird, wird sie mitgezogen. `rollen-und-berechtigungen.md`: Rollen, Rechte und Zuweisung, nur fachlich, ohne technische Details; ändert sich, wer was darf, wird sie mitgezogen |
| `docs/adrs/` | Architekturentscheidungen (ADRs) als `adr_<nummer>_<name>.md`, fortlaufend nummeriert. Neue ADRs nur nach Rücksprache mit dem Menschen; Ablauf und Vorlage in den Skills `frontend-architekt` und `backend-architekt` |
| `docker/` | Dockerfiles, Keycloak-Realm und Login-Theme, DB-Init-Skript |
| `deploy/` | Betrieb auf einem Server: Compose mit Caddy (HTTPS), eine Postgres mit Schemas `radish` und `keycloak`, gehärtete Container (`x-gehaertet`), Images aus ghcr.io, `.env` aus `generate-env.sh`; Anleitung samt Benutzern, SSH, Firewall und Docker-Einstellungen in `deploy/README.md` |

Abhängigkeitsrichtung im C-Teil: `server` → `radish_game` + `radish_logging` +
`radish_protobuf` + `zucchini_api`; `radish_game` → `radish_logging`; `client` →
`radish_protobuf` + `radish_logging`, **nicht** `radish_game`. `radish_logging` hängt an nichts. Client
(Emscripten) und Server (POSIX) schließen sich im Build aus; welcher gebaut wird,
entscheidet allein die Toolchain.

## Datenfluss im Spiel

```
WASM-Client ⇄ Angular GameSocketService ⇄ WS /ws/echo/?token=… ⇄ backend EchoConsumer
   ⇄ UDP [Zucchini-Code 8 B][Spieler-Id 8 B][NetUserRequest]
   ⇄ zucchini_server (Whitelist, schneidet den Code ab)
   ⇄ Shared-Memory-Ringpuffer + Wakeup-FIFO ⇄ server (game-server-core)
```

- Client → Server: `zuc_js_send` (EM_JS) → `Module.sendToChannel` → WS-Textnachricht
  `{"type":"command","data":<base64>}`; der `EchoConsumer` setzt Code und Spieler-Id davor.
- Server → Client: `NetServerMessage` als binäre WS-Frames → `RAD_OnMessageReceived`.
  Textframes sind Ping bzw. `{"type":"identity"}` mit der öffentlichen Spieler-Id. Den
  geheimen Code sieht kein Client.
- Spieler-Id = Spielerkennung, Zeichen für Zeichen in eine `uint64_t` gepackt
  (`RAD_UserIdFromIdentifier`).

**Spielstart:** Lobby → Backend (`api/domain/servers/instance_client.py`, mit Token des
Service-Accounts von `radish-backend`, Rolle `Technischer-User-Backend`) → game-server
`POST /api/instances/<name>/game/start/` → Codes in die Whitelist, `spielstart.json`
schreiben, `SIGUSR1` → `server` setzt das Spiel zurück und richtet es neu ein. Die Karte,
die der Host gewählt hat, reist als `welt` (Weltdefinition wie `world.schema.json`) im
Startdokument mit und ersetzt die Standardwelt aus `RADISH_WORLD_PATH`.
**Spielende:** `server` startet `RADISH_GAME_FINISHED_COMMAND`
(`docker/game-server/register_instance.py game-finished …`) → Backend
`POST /api/servers/<name>/game-finished/`.

## Was über die Grenzen geht

- **Protobuf-Nachrichten** ändern sich immer in `protobuf/`, Server und Client zusammen —
  die Kette steht in `radish/protobuf/CLAUDE.md`.
- **JSON-Formate** haben ein Schema, und beide Seiten testen dagegen:
  `radish/game/schema/spielstart.schema.json` (Backend schreibt, `game` liest),
  `radish/game/schema/world.schema.json` (`radish/assets/worlds/`),
  `radish/client/schema/{sprite,tile,effect}.schema.json` (Backend erzeugt aus der
  Datenbank, Client liest), `radish/backend/schema/notification-payload.schema.json`
  (`payload` der Hinweise: Backend schreibt, Frontend liest; Beispiele daneben unter
  `examples/`). Eine Formatänderung braucht Schema, Beispiele, Leser und
  Erzeuger zusammen.
- **Log-Format:** C-Server, Wasm-Client (in die Browserkonsole), game-server und Backend
  schreiben dieselbe Zeile `[zeitstempel][loglevel][correlation-id][instanz][name]: text`:
  Server und Client über `radish_logging`,
  die beiden Django-Projekte über je eine Kopie von `config/log_config.py`,
  `docker/game-server/register_instance.py` über `logging.basicConfig`. Eine Änderung am
  Format betrifft alle vier und `docs/logging.md`. Das Backend gibt die Correlation-Id
  im Header `X-Correlation-Id` an die Instanz-API des game-servers weiter (`django_guid`
  auf beiden Seiten); `register_instance.py` erzeugt je Aufruf eine und schickt sie ans
  Backend.
- **Hinweise an Spieler:** ein zweiter WebSocket, `ws/notifications/?token=…`, unabhängig vom Spiel. Je Hinweis ein
  Textframe `{"sender", "payload"}`, beide Text. `sender` ist das verschickende Subsystem, z.B. `social.chat`, nie
  ein Spieler; wer was wie oft getan hat, steht im `payload` (ADR 7), einem Text mit JSON nach
  `radish/backend/schema/notification-payload.schema.json`. Je Absender wartet höchstens ein Hinweis; er fasst zusammen, was seit
  der letzten Zustellung geschah. Die Sätze dazu bildet das Frontend. Das Backend
  (`api/interfaces/notifications/views/consumers.py`) löscht ihn beim Zustellen, das Frontend
  (`core/notification.service.ts`) hält ihn im Speicher. Ändert sich das Format, ändern sich beide.
- **Keycloak-Adresse:** Das Frontend hat keine im Build. Es lädt `/config.json` vom
  Backend (`backend/web/interfaces/config_view.py`, Issuer aus `RADISH_KEYCLOAK_BASE_URL`) und
  leitet nach Login und Logout an die eigene Origin zurück.
- **Realm:** `docker/keycloak/realm-radish.json` ist der Realm der Entwicklung. Das
  Server-Image (`docker/keycloak/Dockerfile`) macht daraus per
  `realm-production.jq` den für `deploy/`: ohne Testkonten, Adressen und Secrets als
  `${…}`-Platzhalter, gehärtet. Ein neuer Client oder eine neue localhost-Adresse im Realm
  braucht dort eine Regel, sonst bricht der Image-Build ab. Keycloak liest den Realm nur
  beim ersten Start; danach gleicht ihn der Einmal-Dienst `keycloak-config`
  (`keycloak-config-cli`, `docker/keycloak/Dockerfile` Ziel `config`, Datei aus
  `realm-config.jq`) bei jedem Start ab: Realm-Einstellungen, Clients, Rollen, nie Benutzer
  (ADR 1); im Realm `master` nur den Brute-Force-Schutz (`master-config.jq`, Werte aus
  `haertung.jq`). Ein Feld, das aus `realm-radish.json` verschwindet, muss `realm-config.jq`
  ausdrücklich leeren, sonst bleibt es auf dem Server stehen.
- **Gespiegelte Regeln:** der Client rechnet Sicht und Sichtlinie nach
  (`client/src/control/{visibility,line_of_sight}.c` ↔
  `game/src/control/{visibility,attack_unit}.c`). Das Backend prüft Karten nach den
  Regeln des Weltladers (`backend/api/domain/maps/rules.py` ↔
  `game/src/serialization/world_definition.c`). Das Frontend führt einen neuen Hinweis in die offene Karte ein, wie das
  Backend beim Ablegen (`frontend/src/app/core/notification-summary.ts` ↔ `backend/api/domain/notifications/message.py`).
- **Ein neuer Geländetyp** steht an vielen Stellen: `RAD_TileType_t`
  (`game/include/radish/game/model/model.h`), `game/src/serialization/world_definition.c`
  und `control/start_game.c`, beide Schemas unter `game/schema/`, `NetTileType` in
  `protobuf/tile.proto`, `game-server-core/src/interface/event.c`, im Client
  `io/net_codec.c`, `model/tile.c`, `view/rendering/iso_tile/`
  (eigene Datei + `CMakeLists.txt`) und `iso_tile_images.c`, im Backend
  `api/models/terrain_code.py` mit Migration und Zeile im Seed-Dump, dazu
  `api/domain/maps/world.py` (sein Zeichen) und `api/domain/maps/rules.py`, wenn ein
  Siegfeld darauf liegen darf.
  `git grep -il high_grass` zeigt die vollständige Liste.
- **Assets:** nur die Schrift kommt aus dem Client-Build. Einheiten-, Gelände- und
  Effektbilder gibt es nur in der Datenbank; das Backend ergänzt das Manifest unter
  `/wasm/assets/manifest.json`, das Frontend legt alle Dateien vor `main()` ins
  Wasm-Dateisystem. PNGs müssen RGBA sein.

- **Abhängigkeiten** haben überall eine feste Version (ADR 10): Python-Pakete im Image samt den mitgebrachten,
  npm über `package-lock.json`, Images mit Patch-Stand, GitHub-Actions mit genauem Release, C-Klone mit Commit. Nie
  `latest`, nie nur die Hauptversion. Wer eine anhebt, ändert alle Stellen zugleich; die Liste steht in der
  Root-`README.md` unter „Versionen“. Fehlt in einer `requirements.txt` ein mitgebrachtes Paket, bricht der Image-Build ab.

## Befehle

C-Teil, aus der Repo-Wurzel. Braucht `protoc` und `protoc-gen-c`
(`brew install protobuf protobuf-c`); ohne `check-jsonschema` fallen die Schema-Tests
still weg.

```bash
scripts/fetch-deps.sh jsmn zucchini protobuf-c Unity   # Klone neben radish/
cmake -S radish -B build-host -DCMAKE_BUILD_TYPE=Debug
cmake --build build-host --parallel
ctest --test-dir build-host --output-on-failure
ctest --test-dir build-host -R model                   # einzelner Test (Regex)
```

Klone an anderem Ort (z.B. in einem Worktree):
`-DJSMN_INCLUDE_DIR=… -DZUCCHINI_DIR=… -DUNITY_DIR=… -DPROTOBUF_C_DIR=…`.
Wasm-Client, Backend, game-server und Frontend: siehe die `CLAUDE.md` des jeweiligen
Unterprojekts.

Gesamtsystem:

```bash
docker compose up --build     # alles unter http://localhost:8000, Keycloak auf :8081
```

Dienste: `backend` (:8000), `backend-db` (:5433), `backend-migrate` (läuft einmal und
endet), `game-server` (Django :8090, vier Instanzen auf UDP 9999–10002), `keycloak`
(:8081), `keycloak-db`, `keycloak-config` (gleicht den Realm mit
`docker/keycloak/realm-radish.json` ab, läuft einmal und endet; eine Änderung an der Datei
gilt nach `docker compose up`, ohne `down -v`). Logins aus `docker/keycloak/realm-radish.json`:
`test-user`/`test-user`, `test-user-2`/`test-user-2` (Player), `radish-admin`/`radish-admin`
(nur Radish-Admin), `forum-admin`/`forum-admin` (nur Admin-Forum), `armee-admin`/`armee-admin` (nur Admin-Armee),
`fluff-admin`/`fluff-admin` (nur Admin-Fluff). Hilfsskripte für Tokens und Spiele liegen unter
`scripts/`. Die CI (`.github/workflows/ci.yml`) fährt bei jedem Push C-Tests, Wasm-Build,
Backend, game-server und Frontend und baut danach die Images.
