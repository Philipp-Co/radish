# CLAUDE.md — radish/logging

`radish_logging`: statische C-Bibliothek, das Log von radish. Es benutzen sie der Server
(`radish/game-server-core/`) und die Spielbibliothek (`radish/game/`). Sie hängt an
nichts außer libc und POSIX und wird in der Wurzel vor beiden und vor der Verzweigung
Host/Wasm eingebunden.

## Bauen und Testen

Aus der Repo-Wurzel, im Host-Build (Konfiguration siehe Root-`CLAUDE.md`):

```bash
cmake --build build-host --target radish_logging test_logging
ctest --test-dir build-host -R '^logging$' --output-on-failure
```

## Schnittstelle

Ein Header, `include/radish/logging/logging.h`, eingebunden als
`#include <radish/logging/logging.h>`. Die Begründungen stehen dort im Dateikopf. Den
Überblick über Format, Einstellen und Benutzung gibt `docs/logging.md` (Repo-Wurzel);
ändert sich hier etwas daran, wird sie mitgezogen.

- `RAD_LogInitialize(path, instance, level)` öffnet die Datei zum Anhängen (`NULL`:
  stdout). `level` ist Text (`debug`/`info`/`warning`/`error`, sonst `info` mit einer
  Warnung). Liefert `false`, wenn die Datei nicht aufgeht; dann stdout, `errno` sagt warum.
- `RAD_LogClose()` schließt sie; danach wieder stdout.
- `RAD_LogSetCorrelationId(id)` / `RAD_LogClearCorrelationId()`: 32 Byte, gilt bis zum
  Löschen.
- `RAD_LogCorrelationId()`: die Id, die gerade gilt; leer, wenn keine gesetzt ist.
- `RAD_LogDebug/Info/Warning/Error(name, format, …)`: `name` ist das Modul, das meldet.

Zeilenformat, ein `write` je Zeile, höchstens `RAD_LOG_LINE_LENGTH` Bytes:

```
[zeitstempel][loglevel][correlation-id][instanz][name]: text
```

## Regeln

- **Kennt keinen Nutzer.** Nichts aus `game/`, `game-server-core/` oder sonst radish
  einbinden. Was nur der Server braucht (Umgebungsvariablen, Correlation-Id aus der
  Nachricht), entscheidet der Server und reicht es herein.
- **Liest die Umgebung nicht.** `RADISH_LOG_PATH` und `RADISH_LOG_LEVEL` liest `main` des
  Servers.
- **Privat bleibt privat.** Stufen, Zustand und Hilfsfunktionen stehen `static` in
  `src/logging.c`; öffentlich sind nur die Funktionen oben.
- **Ein Thread, kein Signal-Handler.** Das Modul sperrt nichts und ist nicht
  async-signal-safe.
- Dokumentation im Doxygen-Stil (Skill `c-doxygen`).

## Tests

`test/test_logging.c`, Programm `test_logging`, ctest-Name `logging`. Jeder Test schreibt in
eine eigene Datei unter `/tmp` und liest sie; `tearDown` in `test/main.c` stellt das Log
zurück. Unity-Muster und deutsche Testnamen wie in `radish/game/CLAUDE.md`.
