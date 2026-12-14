# CLAUDE.md — radish/protobuf

Die Nachrichten zwischen Client und Server, und die **einzige** Schnittstelle zwischen
beiden. `CMakeLists.txt` erzeugt daraus in einem einzigen `protoc`-Lauf die Bibliothek
`radish_protobuf`; `protoc` und `protoc-gen-c` kommen vom Host, auch im Wasm-Build. Das
Backend reicht die Bytes nur durch und parst sie nicht.

## Aufbau

- `message.proto` — die Umschläge: `NetUserRequest` (Client → Server: Kommando oder
  Discover-Anfrage nach Welt, Reserve, Einheiten) und `NetServerMessage` (Server →
  Client: `NetCommandResponse` oder `NetEvent`). Beide tragen neben dem Zweig
  `correlation_id`; die Id gehört in die Umschläge, nicht in die einzelnen Nachrichten.
- `event.proto` — `NetEvent` ist ein Spiel- oder ein Tile-Ereignis.
- `command.proto`, `discover.proto`, `game.proto`, `tile.proto` — die Inhalte.

Die generierten Typen (`NetXxx`, `*.pb-c.h`) werden nur an zwei Stellen eingebunden:
`radish/client/src/io/net_codec.c` und die `.c`-Dateien unter
`radish/game-server-core/src/interface/` (`request.c`, `response.c`, `event.c`, `codec.c`
über den privaten `codec_internal.h`).
Überall sonst gibt es nur die eigenen Typen der beiden Seiten.

## Regeln

- **Nummern nie umdeuten:** Feld- und Enum-Nummern werden weder geändert noch neu
  vergeben. Entfernte Felder werden `reserved` (Beispiel: `NetCommandRequest`, Feld 3);
  neue Enum-Werte kommen ans Ende, auch wenn der Name dann nicht mehr ganz passt (siehe
  den Kommentar zu `NetTileType`).
- **Keine Nachricht ohne Feld:** protobuf-c rechnet beim Auspacken mit dem Feld-Array des
  Typs, das bei null Feldern `NULL` ist. Eine Nachricht, die nur „etwas ist geschehen“
  sagt, bekommt deshalb `uint32 reserved = 1;`, das niemand liest.
- Kommentare in den `.proto`-Dateien sind deutsch und nennen die Entsprechung im Spiel
  (`RAD_GameRound`, `RAD_GameEndReason_t`, …).
- Eine neue `.proto`-Datei muss in `CMakeLists.txt` dreimal eingetragen werden:
  `PROTOBUF_PROTO_FILES`, `PROTOBUF_GENERATED_SOURCES`, `PROTOBUF_GENERATED_HEADERS`.

## Eine Nachricht hinzufügen oder ändern

Die Kette läuft durch beide Programme:

1. `.proto` hier.
2. Server: Entpacken in `game-server-core/src/interface/request.c`, Packen in
   `response.c` bzw. `event.c` (+ Test in `game-server-core/test/interface/test_request.c`,
   `test_response.c` bzw. `test_event.c`), Senden in
   `game-server-core/src/main.c` (Abonnent des Spielereignisses bzw. `handle_message`).
3. Client: `client/src/io/net_codec.c` übersetzt in einen eigenen Typ
   (`client/src/include/radish/io/net_types.h`), `io/net_event_manager.c` verteilt ihn,
   ein neuer Handler unter `io/net_event_handler/` schreibt ins Modell — oder für eine
   Anfrage eine neue Datei unter `io/net_request/`. Neue `.c`-Dateien in
   `client/CMakeLists.txt` eintragen.
