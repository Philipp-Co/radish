# Logging

Wie radish loggt: was in einer Zeile steht, wie man die Stufe und das Ziel einstellt,
woher die Correlation-Id kommt und wie ein Modul selbst etwas meldet.

Die maßgebliche Beschreibung steht für den C-Teil im Header
[`radish/logging/include/radish/logging/logging.h`](../radish/logging/include/radish/logging/logging.h),
für game-server und Backend (Django) in `config/log_config.py` des jeweiligen
Projekts. Dieses Dokument fasst sie zusammen und ergänzt, wie sie benutzt werden.

## Überblick

Das Log ist die statische C-Bibliothek `radish_logging` unter
[`radish/logging/`](../radish/logging/). Sie hängt nur an libc und POSIX und kennt
keinen ihrer Nutzer. Es benutzen sie:

- der Server (`radish/game-server-core/`, Programm `server`, im Image `radish_server`);
- die Spielbibliothek `radish_game` (`radish/game/`), als einzige Ausnahme von ihrer
  Regel „nur libc und jsmn“;
- der Wasm-Client (`radish/client/`, Programm `client`), im Browser, siehe
  [Wasm-Client](#wasm-client).

Der game-server (Django im selben Container wie die Server) und das Backend schreiben
dasselbe Format über das `logging`-Paket von Python, siehe
[game-server (Django)](#game-server-django) und [Backend (Django)](#backend-django),
ebenso das Skript, mit dem sich die Instanzen beim Backend melden
([register_instance.py](#register_instancepy)).

## Zeilenformat

Jede Meldung ist genau eine Zeile:

```
[zeitstempel][loglevel][correlation-id][instanz][name]: text
```

Beispiel aus einem Container mit vier Instanzen:

```
[2026-12-10T14:03:12.001Z][INFO   ][-][game-instance-1][main]: Spielstart eingerichtet, Welt 12 x 12 Felder, 2 Mitspieler.
[2026-12-10T14:03:12.345Z][INFO   ][3f2a9c0e5b7d41e800000000000002a1][game-instance-1][game/control/move_unit]: Einheit 4 zieht nicht: die Einheit gibt es nicht
[2026-12-10T14:03:12.346Z][WARNING][3f2a9c0e5b7d41e800000000000002a1][game-instance-1][main]: -> unit nicht abgeschickt -- Ringpuffer voll?
```

| Feld | Inhalt |
|---|---|
| `zeitstempel` | ISO 8601 in UTC mit Millisekunden und `Z`. Sortiert sich als Text richtig. |
| `loglevel` | `DEBUG`, `INFO`, `WARNING` oder `ERROR`, auf sieben Zeichen aufgefüllt. |
| `correlation-id` | 32 Zeichen, solange eine Nachricht bearbeitet wird (siehe unten), sonst `-`. |
| `instanz` | Im Server der Zucchini-Name (`game-instance-1` …), sonst `-`. |
| `name` | Das Modul, das meldet, z.B. `main` oder `game/control/move_unit`. |

Regeln, auf die man sich beim Auswerten verlassen kann:

- **Kein Feld fällt weg.** Fehlt ein Wert, steht `-` in den Klammern.
- **Keine Folgezeilen.** Ein Zeilenumbruch im Text wird zum Leerzeichen; `]`, `\n` und
  `\r` in Correlation-Id, Instanz oder Name werden zu `_`.
- **Höchstens 1024 Bytes** (`RAD_LOG_LINE_LENGTH`), Kopf und Zeilenumbruch eingeschlossen.
  Was länger ist, wird abgeschnitten und endet mit `...`. Instanz und Name werden nach
  63 Zeichen gekürzt.
- **Ein Strom für alle Stufen.** Auch Fehler gehen nicht nach stderr, sondern dorthin,
  wo alles andere hingeht. Die Stufe steht in der Zeile.

## Stufen

Eine Meldung erscheint, wenn ihre Stufe mindestens die eingestellte Schwelle ist.

| Stufe | Im Server |
|---|---|
| `DEBUG` | Jede Nachricht, jedes Kommando, jedes Ereignis, Zeitmessungen. Zum Nachvollziehen eines Spiels bis ins Einzelne. |
| `INFO` | Start, Ende, Spielstart, Spieler verbunden, Spielende; aus `radish_game` das Ergebnis jedes Spielzugs (aufstellen, ziehen, angreifen, Zug abgeben), angenommen wie abgelehnt, dazu Wertung und Sieg. |
| `WARNING` | Etwas ging nicht, der Server läuft weiter: verworfene Nachricht, Ringpuffer voll, Spielende nicht gemeldet, Log-Datei nicht geöffnet. |
| `ERROR` | Der Server kann nicht weiter oder steht ohne Spiel da. |

## Einstellen

Der Server liest beim Start zwei Umgebungsvariablen und gibt sie an
`RAD_LogInitialize` weiter. Die Bibliothek selbst liest die Umgebung nicht.

| Variable | Wirkung | Fehlt oder leer |
|---|---|---|
| `RADISH_LOG_LEVEL` | Die Schwelle: `debug`, `info`, `warning` oder `error`, Groß- und Kleinschreibung egal. | `INFO` |
| `RADISH_LOG_PATH` | Datei, an die angehängt wird (wird angelegt, Rechte `0644`). | stdout |

- Ein **unbekannter Wert** in `RADISH_LOG_LEVEL` gilt als `INFO`; das Log meldet ihn
  dann als `WARNING` unter dem Namen `logging`.
- Lässt sich die **Datei nicht öffnen**, läuft der Server weiter und schreibt nach
  stdout. Eine `WARNING` dort nennt Pfad und Grund.
- Die Datei wird **angehängt**, nicht überschrieben: Startet supervisord den Server neu,
  bleibt das alte Log stehen. Gekürzt oder rotiert wird sie nicht.
- Die Einstellung gilt ab dem Start. Eine **Änderung braucht einen Neustart** des
  Prozesses.

### Auf dem Host

```bash
RADISH_LOG_LEVEL=debug ./build-host/game-server-core/server game-instance-1
```

Ohne `RADISH_LOG_PATH` steht das
Log im Terminal.

### Im Container

`docker-compose.yaml` setzt beim Dienst `game-server` heute keine der beiden Variablen.
Die vier Instanzen loggen also mit `INFO` nach stdout; supervisord reicht das unverändert
an `docker logs` weiter (`stdout_logfile=/dev/stdout`). Für mehr Ausgabe die Variable beim
Dienst eintragen; supervisord und `game-instance-entrypoint.sh` geben die Umgebung an
alle Instanzen weiter:

```yaml
  game-server:
    environment:
      RADISH_LOG_LEVEL: "debug"
```

Ein `RADISH_LOG_PATH` an dieser Stelle gälte für alle vier Instanzen, sie schrieben in
dieselbe Datei. Das geht (jede Zeile ist ein einziger `write` an eine mit `O_APPEND`
geöffnete Datei), die Zeilen lassen sich über das Feld `instanz` wieder trennen. Eine
Datei je Instanz bräuchte eine Zeile je Instanz in `supervisord.conf`.

`RADISH_LOG_LEVEL` gilt im Container auch für Django und gunicorn; `RADISH_LOG_PATH`
nicht, Django schreibt immer nach stdout.

Das Backend liest eine Variable mit demselben Namen
(`radish/backend/config/settings.py`). Es läuft in einem eigenen Container; die beiden
beeinflussen sich nicht.

### Log lesen

```bash
docker compose logs -f game-server                                     # alles
docker compose logs game-server | grep '\]\[game-instance-2\]\['       # eine Instanz
docker compose logs game-server | grep '\]\[game-server\]\['           # nur Django und gunicorn
docker compose logs game-server | grep -E '\]\[(WARNING|ERROR) *\]\['  # nur Probleme
docker compose logs game-server | grep 3f2a9c0e5b7d41e800000000000002a1 # eine Nachricht
docker compose logs backend game-server | grep 92b28e4cfbd54c2db3efaf8db7608a95  # ein Spielstart in beiden
```

## Correlation-Id

Die Correlation-Id verbindet alle Zeilen, die zur Bearbeitung derselben eingehenden
Nachricht gehören, auch über Module hinweg (`main`, `control/…`, `game/control/…`) und
auch wenn Zeilen anderer Instanzen dazwischen stehen.

Gesetzt und gelöscht wird sie an genau einer Stelle: in `dispatch_message` in
[`radish/game-server-core/src/main.c`](../radish/game-server-core/src/main.c). Dort
umschließt sie die Bearbeitung der Anfrage, sobald diese gelesen ist:

```c
RAD_Request_t request;
const RAD_NetCodecResult_t parse_result = RAD_ParseRequestFromMessage(data, size, &request);
if(parse_result != RAD_NET_CODEC_OK) { ... return; }

RAD_LogSetCorrelationId(request.correlation_id);
switch(request.kind) { ... }
RAD_LogClearCorrelationId();
```

Außerhalb davon, also beim Start, beim Spielstart über `SIGUSR1`, bei Zeitereignissen und
beim Herunterfahren, steht `-` im Feld. Auch was vor dem Lesen der Anfrage geschieht,
trägt keine Id: das Verbinden des Absenders („Spieler … verbunden“) und die Warnung zu
einer Nachricht, deren Absender oder Anfrage sich nicht lesen lässt.

**Woher die Id kommt:** aus der Nachricht. Der Wasm-Client erzeugt je Anfrage eine
(`RAD_NewCorrelationId`, 32 Hex-Zeichen aus Zufall) und schickt sie in
`NetUserRequest.correlation_id` mit; der Server liest sie in
`RAD_ParseRequestFromMessage` und setzt sie in `dispatch_message`. So lässt sich eine
Anfrage vom Browser bis in den Server verfolgen. Die Id ist freiwillig: fehlt sie, oder
hat sie nicht das Format (genau 32 Hex-Zeichen in Kleinbuchstaben), setzt der Server
keine, und die Zeilen stehen mit `-`. Eine eigene erzeugt er nicht.

**Zurück zum Client:** Was der Server während der Bearbeitung verschickt, trägt dieselbe
Id in `NetServerMessage.correlation_id`. Die Antwort auf ein Kommando bekommt sie als
Argument (`RAD_SerializeCommandResponseToMessage`), die Ereignisse holen sie beim Packen
aus dem Log (`RAD_LogCorrelationId` in `RAD_PackGameEvent`). Ereignisse ohne Anfrage
(Spielstart, Zeitereignisse) tragen keine.

In Backend und game-server (Django) gilt die Id je HTTP-Anfrage und kommt aus dem
Header `X-Correlation-Id`. Das Backend gibt sie an den game-server weiter, wenn es dort
ein Spiel startet oder abbricht; beide Logs tragen dann dieselbe Id. Mit den Ids der
C-Server ist sie noch nicht verbunden: der Spielstart reist als Datei und Signal zum
Server, nicht als Nachricht.

## Im C-Code melden

### Ein Modul anbinden

1. **Linken.** Das Ziel braucht `radish_logging` in `target_link_libraries`. `server`,
   `radish_game` und `client` haben es schon (`radish_game` und `client` als `PRIVATE`).
2. **Einbinden.**

   ```c
   #include <radish/logging/logging.h>
   ```

3. **Namen festlegen.** Jede Datei legt ihren Namen einmal oben fest. Er ist der Pfad
   unter `src/` ohne Endung; in `radish_game` mit `game/` davor, im Client ohne Vorsilbe
   (dort sagt die Instanz `client`, woher die Zeile kommt):

   ```c
   /// Unter diesem Namen meldet die Datei ins Log (radish/logging/logging.h, Feld name).
   #define RAD_MOVE_UNIT_LOG_NAME "game/control/move_unit"
   ```

4. **Melden.** Wie `printf`, ohne `\n` am Ende:

   ```c
   RAD_LogDebug(RAD_MOVE_UNIT_LOG_NAME, "Einheit %d zieht nicht: %s",
                move->unit, RAD_GameResultText(allowed));
   ```

Initialisieren, Schließen, Instanz und Correlation-Id sind Sache von `main` im Server
bzw. im Client.
Ein Modul ruft nur die vier Meldefunktionen.

### Regeln

- **Kein `printf`** (auch kein `fprintf`, `puts` oder `perror`) in `radish/game/src`,
  `radish/game-server-core/src`, `radish/client/src` und `radish/logging/src`. Gemeldet
  wird über das Log.
- **Eine Meldung, eine Zeile.** Was zusammengehört, wird vorher zusammengebaut (im Server
  z.B. `log_command`) und dann einmal gemeldet, nicht über mehrere Aufrufe verteilt.
- **Jede Zeile steht für sich.** Sie muss ohne die Zeile davor verständlich sein.
- **Deutsch**, wie der Rest des Projekts.
- **Stufe nach der Tabelle oben.** Das Ergebnis eines Spielzugs ist `INFO`, ob er gelingt
  oder abgelehnt wird: Eine Ablehnung ist kein Fehler des Servers, also keine `WARNING`.
  Gemeldet wird im Handler des Kommandos (`RAD_GameHandle…Command`), eine Zeile je Zug, mit
  dem Grund aus `RAD_GameResultText`.
- **Nicht aus einem Signal-Handler.** Formatieren und Schreiben sind nicht
  async-signal-safe. Der Handler setzt ein Flag, gemeldet wird in der Schleife.
- **Ein Thread.** Das Modul sperrt nichts.

### Was `radish_game` meldet

Je Spielzug eine `INFO`-Zeile mit dem Ergebnis, Benutzer als `0x…` wie im Server:

```
[…][INFO   ][…][game-instance-1][game/control/deploy_unit]: Spieler 0x4711: Einheit 0 auf (3,4) aufgestellt
[…][INFO   ][…][game-instance-1][game/control/deploy_unit]: Spieler 0x4711: Einheit 0 nicht auf (4,0) aufgestellt: Feld liegt ausserhalb der Aufstellzone
[…][INFO   ][…][game-instance-1][game/control/move_unit]: Einheit 0 zieht von (2,2) nach (3,2), 1 Feld, danach war der Weg besetzt
[…][INFO   ][…][game-instance-1][game/control/move_unit]: Einheit 0 zieht nicht: Weg ist weiter als die Bewegung der Einheit
[…][INFO   ][…][game-instance-1][game/control/attack_unit]: Einheit 0 greift Einheit 1 auf (4,2) an: 5 Schuesse, 3 Treffer, 3 durch, 0 Schaden, 0 gefallen
[…][INFO   ][…][game-instance-1][game/control/attack_unit]: Einheit 0 greift (4,2) nicht an: Ziel liegt ausserhalb der Reichweite
[…][INFO   ][…][game-instance-1][game/control/end_turn]: Spieler 0x10 gibt den Zug ab, dran ist 0x20, Runde 1 von 10
[…][INFO   ][…][game-instance-1][game/control/end_turn]: Spieler 0x20 gibt den Zug nicht ab: ein anderer ist dran
[…][INFO   ][…][game-instance-1][game/control/victory]: Wertung: Spieler 0x4711 hat 25 Punkte
[…][INFO   ][…][game-instance-1][game/control/victory]: Spiel vorbei: Spieler 0x4711 gewinnt (Wertung nach der letzten Runde)
[…][INFO   ][…][game-instance-1][game/control/victory]: Spiel vorbei ohne Sieger (ein Spieler hat keine Einheit mehr)
```

Beim Sieg ist „ohne Sieger“ der Fehlschlag: Gleichstand nach der letzten Runde, oder
keiner bleibt übrig. Fällt der letzte Bestand eines Spielers, steht davor
`Spieler 0x… hat keine Einheit mehr`.

### Wer heute meldet

| Name | Datei |
|---|---|
| `main` | `radish/game-server-core/src/main.c` |
| `control/loader` | `radish/game-server-core/src/control/loader.c` |
| `control/events/tiles` | `radish/game-server-core/src/control/events/tiles.c` |
| `interface/game_report` | `radish/game-server-core/src/interface/game_report.c` |
| `game/control/deploy_unit` | `radish/game/src/control/deploy_unit.c` |
| `game/control/move_unit` | `radish/game/src/control/move_unit.c` |
| `game/control/attack_unit` | `radish/game/src/control/attack_unit.c` |
| `game/control/end_turn` | `radish/game/src/control/end_turn.c` |
| `game/control/victory` | `radish/game/src/control/victory.c` |
| `logging` | `radish/logging/src/logging.c` (meldet einen unbekannten Wert in `RADISH_LOG_LEVEL`) |
| `main`, `io/net_request/move`, `view/iso_map_view` … | jede Datei unter `radish/client/src/`, die meldet, Instanz `client` ([Wasm-Client](#wasm-client)) |

## Wasm-Client

Der Client im Browser schreibt mit derselben Bibliothek dieselbe Zeile. `main` in
[`radish/client/src/main.c`](../radish/client/src/main.c) ruft als Erstes
`RAD_LogInitialize(NULL, "client", "debug")`:

- **Ohne Datei.** Jede Zeile geht nach stdout. Emscripten reicht stdout an
  `Module.print` weiter, und das Frontend setzt das auf `console.log`
  (`radish/frontend/src/app/shared/game-canvas/game-canvas.component.ts`). In der
  Browserkonsole erscheint deshalb jede Zeile als `console.log`, auch eine `ERROR`; die
  Stufe steht nur im Text. Suchen lässt sie sich im Filter der Konsole, etwa mit
  `[WARNING]` oder `[ERROR`.
- **Instanz `client`.** So unterscheidet sich eine Zeile des Clients von einer des
  Servers, wenn beide nebeneinander liegen.
- **Schwelle fest `DEBUG`.** Im Browser gibt es keine Umgebung, aus der
  `RADISH_LOG_LEVEL` käme. Eine andere Schwelle braucht einen neuen Build.
- **Correlation-Id beim Senden und Empfangen.** Jede Anfrage unter `io/net_request/`
  bekommt beim Packen eine neue Id (`RAD_NewCorrelationId`, im Codec), die in
  `NetUserRequest.correlation_id` an den Server geht. Die Anfrage setzt sie ins Log,
  sobald sie gepackt ist, und nimmt sie weg, bevor sie zurückkehrt: die Zeile „-> …“
  trägt sie. Der Server schickt sie in Antwort und Ereignissen zurück;
  `RAD_NetDispatchServerMessage` setzt sie, während es eine Nachricht verteilt. Ein
  Ereignis, das ein anderer Spieler ausgelöst hat, trägt dessen Id. Was danach in
  späteren Frames abgespielt wird (Animationen), und alles andere steht mit `-`.

```
[2026-12-12T15:10:02.114Z][INFO   ][-][client][main]: Verbindung offen
[2026-12-12T15:10:02.120Z][DEBUG  ][5b0a946e0b7b4026f3a12ec238e33bf7][client][io/net_event_handler/world_size]: <- Discover-Antwort auf x=0 y=0 w=4294967295 h=4294967295: Spielfeld = 12 x 12 Felder
[2026-12-12T15:10:09.871Z][INFO   ][c8720b503337a7024d4489881c3bd83c][client][io/net_request/move]: -> #7 move
[2026-12-12T15:10:09.903Z][INFO   ][c8720b503337a7024d4489881c3bd83c][client][io/net_event_handler/command_response]: <- #7 Antwort: ausgefuehrt (32.0 ms)
```

Die Stufen im Client:

| Stufe | Im Client |
|---|---|
| `DEBUG` | Jedes Ereignis vom Server und jede Discover-Anfrage, dazu was die Views tun (Maus, Auswahl, Animationen). |
| `INFO` | Start und Ende, Verbindung, eigene Spieler-Id, Spiel erstellt und beendet, Runde, wer am Zug ist, jedes eigene Kommando und die Antwort darauf. |
| `WARNING` | Etwas ging nicht, der Client läuft weiter: Nachricht verworfen, Kommando nicht verschickt, ein Ereignis passt nicht zum Modell, ein Bild fehlt. |
| `ERROR` | Der Client kann nicht starten: SDL, Schrift oder eine View fehlen. |

## game-server (Django)

Django im game-server-Container schreibt dieselbe Zeile wie die C-Server daneben. Gebaut
ist sie aus dem `logging`-Paket von Python, nicht nachprogrammiert:
[`config/log_config.py`](../radish/game-server/config/log_config.py) enthält das
`dictConfig`-Dict `LOGGING`, das Django (`settings.LOGGING`) und gunicorn
([`config/gunicorn_conf.py`](../radish/game-server/config/gunicorn_conf.py),
`logconfig_dict`) gleichermaßen anwenden. Ein Handler nach stdout am Root-Logger; alle
Logger geben nur an ihn weiter.

```
[2026-12-11T07:01:56.271Z][WARNING][3f2a9c0e5b7d41e800000000000002a1][game-server][instances.domain.game_files]: Abbruch auf Instanz 'game-instance-1' nicht vollstaendig: keine PID-Datei -- radish_server laeuft nicht
[2026-12-11T07:01:56.272Z][INFO   ][3f2a9c0e5b7d41e800000000000002a1][game-server][gunicorn.access]: 127.0.0.1 "POST /api/instances/game-instance-1/game/cancel/ HTTP/1.1" 204 0 731ms
```

| Feld | Inhalt |
|---|---|
| `zeitstempel` | UTC mit Millisekunden und `Z` (`RadishFormatter`, ein `logging.Formatter` mit `time.gmtime`). |
| `loglevel` | `levelname`, auf sieben Zeichen aufgefüllt. |
| `correlation-id` | Die der Anfrage, von der Middleware [django-guid](https://django-guid.readthedocs.io/); außerhalb einer Anfrage `-`. |
| `instanz` | Fest `game-server`: Django bedient alle Instanzen des Containers. |
| `name` | Der Name des Python-Loggers, z.B. `instances.domain.game_files`, `django.request`, `gunicorn.access`. |

**Correlation-Id.** `django_guid.middleware.guid_middleware` steht als erste Middleware.
Sie übernimmt die Id aus dem Header `X-Correlation-Id`, wenn sie eine UUID ist
(32 Hexziffern ohne Striche gehen), und erzeugt sonst eine neue mit 32 Hexziffern. Eine
ungültige meldet sie als `WARNING` unter `django_guid`. Die Antwort trägt die Id im selben
Header zurück. Der Filter `django_guid.log_filters.CorrelationId` am Handler schreibt sie
in jede Zeile; auch gunicorns Zugriffszeile trägt sie, weil gunicorn sie im selben Thread
schreibt. Beim Starten und Abbrechen eines Spiels schickt das Backend den Header mit; die
Zeilen beider Seiten tragen dann dieselbe Id.

**Was dabei herauskommt:**
- Meldungen der App (`instances.*`), Djangos eigene (`django.request` mit 4xx und 5xx samt
  Traceback) und gunicorns Start-, Worker- und Zugriffszeilen gehen über diesen einen Weg.
  Vorher fehlten Tracebacks im Betrieb ganz, weil Djangos Konsolen-Handler nur bei
  `DEBUG` schreibt.
- `django_guid` selbst meldet erst ab `WARNING`; seine INFO-Zeile je Anfrage fällt weg.
- Die Stufe kommt aus `RADISH_LOG_LEVEL` wie bei den C-Servern. Ein unbekannter Wert
  gilt als `INFO` und wird nach dem Start unter `config.log_config` gemeldet;
  `critical` gilt wie in C nicht.

**Unterschiede zu `radish_logging`,** weil das `logging`-Paket sie nicht von sich aus
macht: Eine Zeile wird nicht auf 1024 Bytes gekürzt, ein `]` in einem Feld nicht ersetzt,
und ein Traceback steht mehrzeilig unter seiner Zeile. `CRITICAL` gibt es als Stufe.

**Melden im Code:** wie in Python üblich.

```python
import logging

logger = logging.getLogger(__name__)
logger.warning("Abbruch auf Instanz '%s' nicht vollstaendig: %s", name, exc)
```

Ein Kind-Logger (`logger.getChild("whitelist")`) hängt an den Namen an und landet über
denselben Handler im Log.

Unter `manage.py runserver` schreibt Django seine Zugriffszeilen weiter über den eigenen
Logger `django.server`, im Format von Django; im Image läuft gunicorn.

Tests: `instances/tests/config/test_log_config.py` (`python manage.py test instances`).

## Backend (Django)

Das Backend schreibt dieselbe Zeile mit `backend` im Feld `instanz`.
[`config/log_config.py`](../radish/backend/config/log_config.py) ist eine Kopie der Datei
im game-server (die beiden Projekte teilen keinen Python-Code); wer das Format ändert,
ändert beide. `settings.LOGGING` wendet sie an, `config/asgi.py` meldet eine unbekannte
Stufe.

```
[2026-12-11T07:36:44.318Z][INFO   ][-][backend][daphne.cli]: Starting server at tcp:port=8766:interface=127.0.0.1
[2026-12-11T07:36:47.493Z][WARNING][92b28e4cfbd54c2db3efaf8db7608a95][backend][django.request]: Unauthorized: /api/client/games/
127.0.0.1:54243 - - [11/Dec/2026:07:36:47] "GET /api/client/games/" 401 58
```

Wie im game-server:
- `django_guid.middleware.guid_middleware` als erste Middleware, Header
  `X-Correlation-Id`, die Antwort trägt die Id zurück.
- Die Stufe kommt aus `RADISH_LOG_LEVEL` und gilt jetzt für alle Logger. Vorher galt sie
  nur für `api.*`, alles andere fiel weg.
- `django.request` (4xx, 5xx samt Traceback) geht ins Log.

Anders als im game-server:
- **daphne:** Seine eigenen Meldungen (`daphne.cli`, `daphne.server`) laufen über
  `logging` und haben das Format. Seine **Zugriffszeilen** (HTTP, `WSCONNECT`,
  `WSDISCONNECT` …) schreibt daphne selbst in einen Stream; sie bleiben in seinem
  NCSA-Format, wie die dritte Zeile oben.
- **WebSocket:** Die Middleware von django_guid greift nur bei HTTP. Im
  `EchoConsumer` (`api/interfaces/player/views/consumers.py`) steht deshalb `-` im Feld.
- **Weitergabe:** `api/domain/servers/instance_client.py` schickt die Id der laufenden
  Anfrage im Header `X-Correlation-Id` mit, wenn es ein Spiel auf einer Instanz startet
  oder abbricht. Außerhalb einer Anfrage geht kein Header mit.

Tests: `api/tests/config/test_log_config.py` und
`api/tests/domain/servers/test_instance_client.py` (`python manage.py test api web`).

## register_instance.py

[`docker/game-server/register_instance.py`](../docker/game-server/register_instance.py)
meldet eine Instanz beim Backend an (`register`) und ab (`deregister`) und meldet das
Spielende (`game-finished`, gestartet von `radish_server`). Es läuft nicht in Django und
richtet sich das Standard-`logging` selbst ein: `logging.basicConfig` nach stdout, Zeit in
UTC über `logging.Formatter.converter = time.gmtime`, Millisekunden und `Z` im
Formatstring.

```
[2026-12-11T08:09:47.301Z][INFO   ][ab4cc95c244b43c1aad97e288d101d64][-][register_instance]: Instanz 'gs1-game-instance-1' registriert: {…}
[2026-12-11T08:09:47.689Z][ERROR  ][6cbf55ce8499438a919e62d6a16b70fe][-][register_instance]: 500 von http://backend:8000/api/servers/gs1-game-instance-1/game-finished/: {"detail": "…"}
```

- **Correlation-Id:** Jeder Aufruf des Skripts erzeugt seine eigene (`uuid4().hex`) und
  schickt sie im Header `X-Correlation-Id` an das Backend; die Anfrage an Keycloak bekommt
  keinen. Das Backend übernimmt die Id. Beim Spielende gibt es sie mit dem Abbruch an den
  game-server weiter, Skript, Backend und game-server tragen dann dieselbe Id. Mit der
  Id von `radish_server`, der das Skript startet, ist sie nicht verbunden.
- **Instanz:** bleibt leer, `-`.
- **Name:** `register_instance`.
- **Stufen:** INFO für Erfolg; WARNING für die harmlosen Ablehnungen (400 Name schon
  vergeben, 404 nicht registriert, 409 kein laufendes Spiel); ERROR für alles, was mit
  Exit-Code 1 (oder 2 bei falschem Aufruf) endet, samt Antwort des Backends. Netzwerkfehler
  enden mit einer ERROR-Zeile statt eines Tracebacks; die Exit-Codes sind unverändert.
- Die Stufe kommt aus `RADISH_LOG_LEVEL`, die das Skript von `radish_server` bzw. dem
  Entrypoint erbt; unbekannt gilt `INFO` mit einer WARNING.

## Schnittstelle des C-Logs

| Funktion | Zweck |
|---|---|
| `RAD_LogInitialize(path, instance, level)` | Stellt das Log ein und öffnet die Datei (`NULL`: stdout). `false`, wenn die Datei nicht aufgeht; dann stdout, `errno` sagt warum. Darf mehrmals gerufen werden. |
| `RAD_LogClose()` | Schließt die Datei; danach wieder stdout. Instanz, Schwelle und Correlation-Id bleiben. |
| `RAD_LogSetCorrelationId(id)` | Setzt die Id für alle folgenden Zeilen. `NULL` oder leer: wie Löschen. |
| `RAD_LogClearCorrelationId()` | Ab jetzt `-` im Feld. |
| `RAD_LogCorrelationId()` | Die Id, die gerade gilt, wie sie im Feld steht; leer, wenn keine gesetzt ist. Nie `NULL`. |
| `RAD_LogDebug/Info/Warning/Error(name, format, …)` | Schreibt eine Zeile, `format` wie bei `printf`. Der Compiler prüft das Format. |

Vor `RAD_LogInitialize` geht jede Zeile nach stdout, mit Schwelle `INFO` und ohne Instanz.
So erscheint auch ein falscher Aufruf des Servers, bevor das Log eingestellt ist. Nach
`RAD_LogClose` geht sie ebenfalls nach stdout, aber mit der eingestellten Schwelle und
Instanz.

## Bauen und Testen

```bash
cmake --build build-host --target radish_logging test_logging
ctest --test-dir build-host -R '^logging$' --output-on-failure
```

Weiteres zur Bibliothek steht in [`radish/logging/CLAUDE.md`](../radish/logging/CLAUDE.md).
