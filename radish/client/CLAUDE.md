# CLAUDE.md — radish/client

Das Wasm-Programm `client` (Emscripten + SDL2), eingebettet ins Frontend. Linkt
`radish_game` **nicht**: vom Server weiß der Client nur, was über Protobuf kommt, und
hält dafür eigene Typen.

## Bauen und Testen

```bash
source emsdk/emsdk_env.sh
emcmake cmake -S radish -B radish/build && cmake --build radish/build --target client
```

- **Der Link-Schritt überschreibt immer `radish/web/client.{js,wasm}`** und
  `radish/web/assets/` — auch aus einem Build-Verzeichnis außerhalb des Repos, der Pfad
  steht fest im Ziel. Zum reinen Übersetzen einzelne Objektdateien bauen
  (`make -C radish/build/client src/main.c.o`) statt `client` zu linken.
- SDL2/SDL_image kommen aus den Klonen `SDL/` und `SDL_image/` (abgespeckt,
  `radish/cmake/sdl2.cmake`), nicht aus den Emscripten-Ports — kein `-sUSE_SDL`.
- Getestet wird auf dem Host, was ohne SDL auskommt:
  `ctest --test-dir build-host -R '^client$|^schema_(sprite|tile|effect)' --output-on-failure`.

Die Quellen stehen einzeln in `CMakeLists.txt` (kein Glob): jede neue `.c`-Datei dort
eintragen, und in `test/CMakeLists.txt`, wenn ein Test sie braucht.

## Brücke zum Frontend

- JS ruft C nur über die Funktionen in `-sEXPORTED_FUNCTIONS` (`CMakeLists.txt`):
  `RAD_OnMessageReceived`, `zuc_on_connection_state`, `RAD_ClientSetPlayerId`,
  `RAD_ClientShutdown` (beim Verlassen der Spielansicht). Eine neue
  Funktion für JS muss dort hinein; aufgerufen wird sie per `ccall` in
  `radish/frontend/src/app/shared/game-canvas/game-canvas.component.ts`.
- C ruft JS über `EM_JS` `zuc_js_send` (`src/io/net_transport.c`) → `Module.sendToChannel`.
- Das Modul heißt `createZucchiniModule` (`-sMODULARIZE`). Die Werte von
  `ZucConnectionState` (`src/main.c`) stehen als Konstanten auch im Frontend — beide
  Seiten zusammen ändern.

## Aufbau

- **`src/io/`** — die Verbindung. `net_codec.c` ist die einzige Datei mit protobuf-c und
  übersetzt in eigene Typen (`include/radish/io/net_types.h`). `net_event_manager.c`
  verteilt in drei Gruppen (Kommando-Antwort, Spiel-, Tile-Ereignis), je Gruppe ein
  Abonnent, alle Zeiger müssen gefüllt sein. `net_event_handler/` hat je Ereignis eine
  Datei und schreibt ins **Modell**, nie in die Darstellung. `net_request/` je Anfrage eine
  Datei. `net_inbox.c` gibt die nächste Nachricht erst heraus, wenn die View abgespielt
  hat, was die vorige ausgelöst hat.
- **`src/model/`** — ein Abbild dessen, was der Server geschickt hat, keine Simulation.
  Views erfahren Änderungen über `model/events/observable.h`.
- **`src/control/`** — aus Eingaben werden Kommandos. Ausgeführt wird erst, was der Server
  bestätigt (`io/net_event_handler/command_response.c`). `visibility.c` und
  `line_of_sight.c` rechnen Regeln aus `radish/game/src/control/` nach (`visibility.c`,
  `attack_unit.c`) — beide Seiten zusammen ändern. Geländewerte kommen vom Server;
  `terrain.c` rechnet daraus nur Betretkosten und Begehbarkeit.
- **Log** — über `radish_logging` (`docs/logging.md`, Abschnitt Wasm-Client), kein
  `printf`. Jede Datei, die meldet, legt oben `RAD_<DATEI>_LOG_NAME` fest: ihren Pfad unter
  `src/` ohne Endung. Eine Meldung ist eine Zeile; was aus Teilen besteht, wird vorher
  gebaut (`io/net_event_handler/common.h`: `RAD_IoNetAppendText`).
- **`src/view/`** — SDL2 auf das Canvas. Rendering-Typen `RAD_Iso*`, bewusst getrennt vom
  Modell; je Tile-Typ eine Datei unter `view/rendering/iso_tile/`; Text aus einem
  Bitmap-Atlas (`bitmap_font.c`, kein SDL_ttf). `view/state/` hält Zustandsmaschinen von
  Bedienelementen (`button.c`): ohne SDL und ohne andere Module des Projekts, auf dem Host
  getestet.

## Assets

- Aus dem Build kommt nur die Schrift (`publish_assets.cmake` → `radish/web/assets/` mit
  Hash im Namen + `manifest.json`). Einheiten-, Gelände- und Effektbilder liefert das
  Backend aus der Datenbank; das Frontend schreibt alle Dateien des Manifests vor `main()`
  ins Wasm-Dateisystem. Im C-Code stehen deshalb absolute Pfade wie
  `/assets/fonts/michroma/michroma_32.fnt`.
- PNGs müssen RGBA sein — das abgespeckte SDL wandelt andere Formate nicht um, und
  `IMG_LoadTexture` scheitert dann beim Start.
- `schema/{sprite,tile,effect}.schema.json` beschreiben die JSON-Dateien zu den Bildern.
  Die Leser (`view/rendering/iso_{unit,tile,effect}_sprite.c`) müssen genau das annehmen,
  was das Schema annimmt; `test_client` prüft sie gegen die Beispiele unter
  `test/schema/`. Erzeugt werden die Dateien vom Backend
  (`radish/backend/api/domain/{sprites,tiles,effects}/document.py`), das sie gegen
  dasselbe Schema testet. Eine Formatänderung braucht Schema, Leser, Beispiele und
  Backend zusammen.

Stil, Unity-Muster und deutsche Testnamen wie in `radish/game/CLAUDE.md`.
