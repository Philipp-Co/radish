# CLAUDE.md — radish/game

`radish_game`: statische C-Bibliothek mit der Spiellogik. Der Server
(`radish/game-server-core/`) hält damit das Spiel; der Client linkt sie **nicht**.

## Bauen und Testen

Aus der Repo-Wurzel, im Host-Build (Konfiguration siehe Root-`CLAUDE.md`):

```bash
cmake --build build-host --target radish_game
cmake --build build-host --target test_model && ctest --test-dir build-host -R '^model$' --output-on-failure
./build-host/game/test/model/test_model        # direkt, mit Datei/Zeile je Testfunktion
ctest --test-dir build-host -R '^schema_(world|spielstart)'
```

Testprogramme: `game`, `model`, `control_events`, `control_move_unit`,
`control_start_game`, `control_dice`, `control_visibility`. Die Schema-Tests brauchen
`check-jsonschema` und entfallen sonst still.

## Harte Regeln

- **Keine Umgebungsabhängigkeit:** kein SDL, kein Emscripten, kein POSIX, nur libc,
  jsmn (`PRIVATE`) und das Log `radish_logging` (`PRIVATE`, siehe `radish/logging/`).
  Das Log ist die einzige Ausnahme und bleibt es: gemeldet wird damit, nicht mit `printf`. Auch kein `rand()`: gewürfelt wird mit PCG32 und eigenem Seed
  (`src/control/dice.c`), damit derselbe Seed auf Host und Wasm dieselbe Folge gibt und
  Tests feste Würfe erwarten können.
- **Kapselung:** öffentlich ist nur `include/radish/game/` (Fassade `game.h`,
  `control/command/command.h`, `control/events/`, `control/start_game.h`,
  `model/tile/tile.h`, `model/unit/unit.h`, `user.h`). Alles andere liegt unter
  `src/include/radish/game/` und bleibt privat. `RAD_Game_t`, `RAD_World_t`,
  `RAD_Turn_t` sind von außen unvollständige Typen — Zugriff nur über Funktionen.
  Herausgegeben wird **kopiert**, nie ein Zeiger in die Welt (`src/view.c`).
- **Welt-Invarianten:** höchstens eine Einheit pro Tile; Positionen schreiben nur
  `RAD_WorldSpawnUnit`, `RAD_WorldDeployUnit`, `RAD_WorldMoveUnit`,
  `RAD_WorldRemoveUnit`. `RAD_WorldIsConsistent` prüft das nach.
- Einheiten über `RAD_UnitId_t` (Slot-Index, nie neu vergeben), Benutzer über
  `RAD_UserId_t` (`0` = `RAD_USER_NONE`). Feste Größen statt dynamischer:
  `RAD_MAX_UNITS`, `RAD_MAX_PLAYERS` in `src/include/radish/game/game_definitions.h`.
- **Nummern auf der Strecke sind fest:** Kommandoarten werden nie neu vergeben, neue
  Enum-Werte, die über Protobuf gehen (Spielende-Grund, Tile-Typ), kommen hinten an.

## Aufbau

- `src/model/` — Spielzustand und seine Regeln (Welt, Zug, Einheitenpool, Reserve,
  Spieler). Kennt weder Absender noch Abonnenten.
- `src/control/` — was von außen geschieht: je Kommandoart ein Modul (`deploy_unit.c`,
  `move_unit.c`, `attack_unit.c`, `end_turn.c`, Gemeinsames in `unit_turn.c`), dazu
  `visibility.c`, `dice.c`, `victory.c`, `start_game.c` (liest und richtet den Spielstart
  ein) und `events/event_manager.c`.
- `src/serialization/` — Weltdefinition aus JSON über jsmn; nach außen nur
  `RAD_LoadWorldFromFile`.
- `src/game.c`, `player.c`, `view.c`, `tile.c` — die Fassade aus `game.h`.

Ein Kommando geht über `RAD_GameExecuteCommand` hinein (gibt `void` zurück); was es
bewirkt hat, kommt nur über Ereignisse heraus. Der Event-Manager hat je Gruppe genau einen
Abonnenten, `Subscribe` ersetzt die ganze Gruppe, und `Publish` prüft nicht auf `NULL` —
ein Abonnent muss alle Zeiger seiner Gruppe füllen.

Der Client rechnet Sicht (`visibility.c`) und Sichtlinie (`RAD_GameHasLineOfSight` in
`attack_unit.c`) in `radish/client/src/control/` nach. Wer die Regel hier ändert, ändert
sie dort mit.

## Schemas

- `schema/world.schema.json` — Weltdefinition; geprüft werden `radish/assets/worlds/*.json`
  und `test/schema/invalid/`.
- `schema/spielstart.schema.json` — die Spielstart-Datei. Geschrieben vom Backend
  (`radish/backend/api/domain/servers/instance_client.py`), gelesen von `start_game.c`;
  Beispiele unter `test/schema/spielstart/{valid,invalid}/`, die auch
  `test_server_control` und die Python-Tests benutzen. Eine Änderung braucht Schema,
  Leser, Beispiele und das Dokument im Backend zusammen. Die optionale `welt` (die Karte
  des Hosts) hat das Format von `world.schema.json`, steht dort aber noch einmal
  (`$defs/welt`): ein neues Geländezeichen gehört in beide Schemas. `start_game.c`
  prüft sie beim Lesen mit dem Weltleser und lädt sie beim Einrichten.

## Stil

Allman-Klammern, 4 Leerzeichen, `if(`/`for(` ohne Leerzeichen. Präfix `RAD_` überall,
auch für `static`-Helfer; Typen mit `_t`; `RAD_CreateX` liefert Zeiger oder `NULL`,
`RAD_DestroyX(T **)` gibt frei und setzt `NULL`; `int32_t` statt `int`. Header-Guards
`__RAD_…_H__`. Doku-Kommentare mit `///`, deutsch, erklären das Warum. `assert` nur für
eigene Programmierfehler; was von außen kommt, wird geprüft und per Rückgabewert
abgelehnt.

## Tests

`test/` spiegelt `src/`: je Modulverzeichnis ein Verzeichnis und genau ein Programm,
angemeldet mit `rad_add_game_test(<name> main.c …)` in dessen `CMakeLists.txt` plus
`add_subdirectory` in `test/CMakeLists.txt`. Tests sehen den privaten Suchpfad. Unity
läuft ohne Ruby-Generator: eine neue Testfunktion braucht Prototyp und `RUN_TEST` in der
`main.c` des Verzeichnisses; `setUp`/`tearDown` stehen nur dort. Testnamen sind deutsch
und beschreiben das Verhalten (`test_world_tile_entfernen_ist_idempotent`).
