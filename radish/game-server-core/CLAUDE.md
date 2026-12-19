# CLAUDE.md — radish/game-server-core

Das Host-Programm `server` (im Image `radish_server`): hält genau ein Spiel und hängt über
die Zucchini-Api (Ringpuffer im Shared Memory + Wakeup-FIFO) an `zucchini_server`, der
die UDP-Pakete annimmt. Nur im Host-Build (POSIX), nie unter Emscripten.

## Bauen, Testen, Starten

Aus der Repo-Wurzel:

```bash
cmake --build build-host --target server
ctest --test-dir build-host -R '^server_' --output-on-failure
RADISH_WORLD_PATH=radish/assets/worlds/default.json ./build-host/game-server-core/server <zucchini-name>
```

Laufen kann der Server nur neben einem `zucchini_server -n <zucchini-name> -p <port>` mit
demselben Namen (aus dem `zucchini/`-Klon, nicht Teil dieses Builds). Im Container startet
`docker/game-server/game-instance-entrypoint.sh` beide als Paar.

| Variable | Bedeutung |
|---|---|
| `RADISH_WORLD_PATH` | Standardwelt; ohne sie Grund in größter Form, unlesbar → Abbruch. Bringt der Spielstart eine `welt` mit (die Karte des Hosts), ersetzt sie die beim Einrichten |
| `RADISH_GAME_START_PATH` | Spielstart-Datei, geschrieben vom Django der Instanz |
| `RADISH_GAME_PID_PATH` | eigene PID, erst geschrieben, wenn der `SIGUSR1`-Handler steht |
| `RADISH_GAME_FINISHED_COMMAND` | Programm, das das Spielende meldet (`register_instance.py`) |
| `RADISH_LOG_PATH` | Datei des Logs, angehängt; ohne sie stdout. Lässt sie sich nicht öffnen, läuft der Server mit stdout weiter |
| `RADISH_LOG_LEVEL` | `debug`, `info`, `warning` oder `error`; ohne sie (oder unbekannt) `info` |

## Aufbau

- **`src/main.c`** — die Schleife: Ringpuffer leeren (`ZUC_ApiReceive`), dann warten
  (`ZUC_ApiWait`); ein Wakeup heißt „es liegt etwas an“, nicht „eine Nachricht“.
  `handle_message` liest zuerst den Absender (8 Byte, vom Backend gesetzt), dann entpackt
  `dispatch_message` die Anfrage einmal (`RAD_ParseRequestFromMessage`) und verteilt nach
  ihrem Zweig: Discover-, Reserve-, Einheiten-Anfrage oder Kommando. Wer ein Kommando
  schickt, wird mit `RAD_ControlAddUser` aufgenommen (einen Beitritt gibt es im Protokoll
  nicht). `SIGUSR1` setzt das Spiel zurück und richtet es aus der Spielstart-Datei neu ein.
  Die Abonnenten der Spielereignisse stehen ebenfalls hier und machen daraus Nachrichten
  je Spieler.
- **`src/interface/`** — nur Bytes: `request.c` liest Absender, Anfragen und Kommandos,
  `response.c` schreibt die Antwort auf ein Kommando, `event.c` die Spielereignisse;
  `codec.h` hat das gemeinsame Ergebnis `RAD_NetCodecResult_t`, der private
  `src/interface/codec_internal.h` die gemeinsamen Hilfen (Packen, Schrittgrenze).
  protobuf-c sehen nur die `.c`-Dateien dort und dieser Header, kein Header unter
  `src/include/`. `game_report.c` meldet das Spielende über
  `RADISH_GAME_FINISHED_COMMAND`. Ändert nie einen Spielzustand, kennt Zucchini nicht.
  Einzige Ausnahme vom „nur Bytes“: `event.c` und `response.c` lesen beim Packen die
  Correlation-Id aus dem Log (`RAD_LogCorrelationId`).
- **`src/control/`** — Bedeutung: `execute.c` ist die **einzige** Stelle, die entscheidet,
  ob ein Kommando gilt — erst darf-er-das (spielt mit, ist am Zug, Figur gehört ihm, Einheit
  darf in diesem Zug noch ziehen/angreifen), dann `RAD_GameExecuteCommand`. Die Regeln
  von Aufstellen, Ziehen und Angreifen samt Besitz und Zug fragt sie beim Spiel
  (`RAD_GameCheck*` mit dem Absender); das Spiel prüft sie beim Ausführen noch einmal. `loader.c`
  legt das Spiel an bzw. neu an (`RAD_ControlCreateGame`, `RAD_ControlResetGame`) und
  besitzt dessen Event-Manager. Dazu `message_timing.c` und `events/tiles.c`.
- **Log** — die Bibliothek `radish_logging` (`radish/logging/`, siehe dort und
  `docs/logging.md`). `main` initialisiert sie nach der Argumentprüfung mit
  `RADISH_LOG_PATH`, dem Zucchini-Namen als Instanz und `RADISH_LOG_LEVEL` und schließt
  sie auf jedem Ausgang. Die
  Correlation-Id setzt und löscht nur `dispatch_message`, um die Bearbeitung der gelesenen
  Anfrage herum.
  Jede Datei meldet unter ihrem Pfad als Name (`main`, `control/loader`,
  `interface/game_report`, …).

Die Teilnehmerliste gehört dem Spiel; `RAD_ControlAddUser`, `RAD_ControlBindUserUnit`
usw. reichen nur durch, bleiben aber der Weg von außen.

## Regeln

- **Nichts verraten:** was an einen Spieler geht, läuft über die `…For`-Funktionen
  (`RAD_ControlUnitAtFor`, `RAD_ControlTileAtFor`) — fremde Einheiten nur, wenn er sie
  sieht. Die Antwort auf ein Kommando geht nur an den Absender, Ereignisse an jeden, der
  sie sehen darf.
- Eingaben von außen (Koordinaten aus einer Discover-Anfrage usw.) werden geprüft und
  abgelehnt, nie per `assert` — ein Client darf den Server nicht anhalten.
- Das Ergebnis eines Kommandos (`RAD_ControlResult_t`) geht als `success` plus Text aus
  `RAD_ControlResultText` an den Absender. Ein neuer Wert kommt hinten an die Aufzählung
  und braucht dort seinen Text.
- Neue Kommandoart oder neues Ereignis: siehe `radish/protobuf/CLAUDE.md` für die ganze
  Kette über Server und Client.

## Tests

`test_server_control` (`test/control/`) und `test_server_interface` (`test/interface/`)
übersetzen die Quellen, die sie prüfen, direkt mit und linken `radish_logging` — es gibt keine Bibliothek, und
`main.c` wird nicht getestet. Braucht ein Test eine neue Quelldatei, gehört sie in
`test/CMakeLists.txt`. `RAD_SCHEMA_EXAMPLES_DIR` zeigt auf `radish/game/test/schema/`
(die Spielstart-Beispiele). Unity-Muster, Stil und deutsche Testnamen wie in
`radish/game/CLAUDE.md`.
