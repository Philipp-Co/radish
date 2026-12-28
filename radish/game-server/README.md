# game-server

Django-Projekt fuer die Betriebs-Oberflaeche der Game-Server-Instanzen, die
auf diesem Host laufen. Nicht zu verwechseln mit
[`radish/backend/`](../backend/): das ist die Matchmaking-API
(`Game`/`GameServer`/`Player`), die nur *verwaltet*, wer mit wem in welchem
Spiel steckt. Dieses Projekt hier soll die dahinter stehenden Prozesse
tatsaechlich starten, stoppen und ueberwachen koennen -- also
`zucchini_server` + `radish_server` (siehe
[`radish/game-server-core/`](../game-server-core/)), jeweils ein Paar pro
Instanz.

## Stand

Die App `instances` stellt die Endpunkte bereit, ueber die das Backend die
Instanzen steuert (siehe unten). Startet der Host ein Spiel aus der Lobby,
ruft das Backend `game/start/` auf. Der Aufruf ist synchron: die Instanz setzt
das Spiel noch im Request auf (eine Datei schreiben, den C-Prozess darueber
informieren) und antwortet erst danach mit 200 -- dann laeuft das Spiel, und
die Spieler verlassen die Lobby.

Aufsetzen heisst: Django legt die Spieldaten als Datei ab und weckt
`radish_server` per `SIGUSR1`. Je Instanz gibt es dafuer ein Verzeichnis:

```
$RADISH_GAME_DATA_DIR/<instanz>/      z.B. /run/radish/game-instance-1/
├── spielstart.json     schreibt Django (atomar: .tmp, dann umbenennen)
└── radish_server.pid   schreibt radish_server, sobald sein SIGUSR1-Handler steht
```

Angelegt und beim Start der Instanz geleert wird es von
[`game-instance-entrypoint.sh`](../../docker/game-server/game-instance-entrypoint.sh),
das `radish_server` auch die beiden Pfade mitgibt (`RADISH_GAME_START_PATH`,
`RADISH_GAME_PID_PATH`). Auf das Signal liest `radish_server` die Datei neu
und schreibt ins Log, wer antritt, mit wie vielen Einheiten und auf einer wie
grossen Welt; fehlt sie, ist kein Spiel mehr angesetzt. Der Abbruch loescht die
Datei und schickt dasselbe Signal.

**Keine Rueckmeldung des C-Prozesses:** 200 heisst "Datei liegt, Prozess ist
benachrichtigt", nicht "Prozess hat sie gelesen". Nur wenn es gar keinen
laufenden `radish_server` gibt (PID-Datei fehlt oder ist veraltet), antwortet
`game/start/` mit 500 -- das Spiel bleibt dann in der Lobby.

Kein Modell; die Endpunkte nehmen nur Aufrufe des Backends an (siehe
[Anmeldung](#anmeldung)). Die Instanzverwaltung (starten, stoppen ueber
supervisord) kommt in einem spaeteren Schritt. Unter
welcher URL das Backend diese Endpunkte erreicht, meldet die Instanz beim
Registrieren mit (`RADISH_GAME_SERVER_CONTROL_URL`, siehe
[`docker-compose.yaml`](../../docker-compose.yaml)).

## Endpunkte

Der Body von `game/start/` sind die Spieldaten nach
[`radish/game/schema/spielstart.schema.json`](../game/schema/spielstart.schema.json):
beide Spieler (Keycloak-Name, Spieler-Kennung) mit ihren Armeen samt allen
Katalogwerten, die Werte des Gelaendes und die Karte, die der Host gewaehlt hat
("welt", eine Weltdefinition wie in `radish/game/schema/world.schema.json`) -- die
Instanz braucht keinen Zugriff aufs Backend. An der Karte prueft Django nur, dass
sie ein Objekt ist; ob das Spiel sie laden kann, prueft `radish_server` beim Lesen.
Ohne "welt" spielt die Instanz ihre Standardwelt (`RADISH_WORLD_PATH`).

Django REST Framework, klassenbasierte Views in
[`instances/interfaces/`](instances/interfaces/), eine Datei je View; die
Logik dahinter liegt in [`instances/domain/`](instances/domain/). `<name>` ist der Name der Instanz in
diesem Container, wie `docker/game-server/supervisord.conf` ihn vergibt (z.B.
`game-instance-1`) -- zugleich ihr Zucchini-Name. Das Backend kennt ihn als
`GameServer.instance_name`; sein `GameServer.name` ist
`<RADISH_GAME_SERVER_ID>-<name>`, damit er ueber alle Container eindeutig ist.

| Methode | Pfad                                  | View             | Antwort |
|---------|---------------------------------------|------------------|---------|
| POST    | `/api/instances/<name>/game/start/`   | `GameStartView`  | 200 + `{"instance": ..., "status": "ready"}`, 400 ohne zwei Spieler unter `spieldaten`, ohne Liste unter `gelaende` oder mit einer `welt`, die kein Objekt ist, 500 wenn die Datei nicht zu schreiben ist oder kein `radish_server` laeuft |
| POST    | `/api/instances/<name>/game/cancel/`  | `GameCancelView` | 204, loescht die Spielstart-Datei und benachrichtigt `radish_server` |

### Anmeldung

Jeder Aufruf braucht im Header `Authorization: Bearer <token>` ein
Keycloak-Access-Token des Backends. Das Backend holt es per
Client-Credentials-Grant mit dem Client `radish-backend`
([`service_token.py`](../backend/api/domain/servers/service_token.py)) --
dasselbe Verfahren wie in der Gegenrichtung, wo sich die Instanzen mit
`radish-game-server` beim Backend melden.

`InstanceAPIView` haengt dafuer zwei Klassen an alle Endpunkte
([`instances/interfaces/auth/`](instances/interfaces/auth/)):

- `KeycloakJWTAuthentication` prueft wie das Backend die Signatur (RS256 gegen
  Keycloaks JWKS-Endpunkt), den Ablauf, den Issuer (`RADISH_KEYCLOAK_BASE_URL`)
  und die Audience `radish-game-server`, die ein Audience-Mapper am Client
  `radish-backend` ins Token schreibt. Die Schluessel holt sie ueber
  `RADISH_KEYCLOAK_INTERNAL_BASE_URL`. PyJWT direkt statt simplejwt wie im
  Backend: simplejwt braucht `django.contrib.auth` samt Datenbank.
- `HasBackendRole` verlangt die Realm-Rolle `Technischer-User-Backend`, die nur
  der Service-Account von `radish-backend` traegt, und dass das Token von diesem
  Client stammt (Klaim `azp`, ADR 2).

Ohne Token oder mit einem ungueltigen antwortet die API mit 401, mit einem
gueltigen ohne die Rolle mit 403. Tokens des Service-Accounts
`radish-game-server` haben die Audience `radish-backend` und kommen deshalb
nicht durch. Eine CSRF-Pruefung gibt es nicht (keine Session, kein Browser).

Der Container selbst faehrt aber schon Django und die Game-Instanzen
nebeneinander und haelt alle am Leben: [`supervisord`](../../docker/game-server/supervisord.conf)
uebernimmt die Rolle von "etwas wie systemd" -- stuerzt Django oder eines der Paare
`zucchini_server`/`radish_server` ab, startet supervisord neu, was abgestuerzt
ist (siehe [`game-instance-entrypoint.sh`](../../docker/game-server/game-instance-entrypoint.sh)
fuer die Prozesspaarung der beiden C-Programme).

Vier Instanzen, `game-instance-1` bis `-4` auf den UDP-Ports 9999 bis 10002.
Name und Port je Instanz stehen als Paar in `supervisord.conf`
(`game-instance-entrypoint.sh <name> <port>`); jede meldet sich einzeln beim
Backend an. Eine weitere Instanz ist eine weitere
`[program:game-instance-N]`-Sektion mit dem naechsten Port, dazu die Spanne
in `EXPOSE` (Dockerfile) und `ports:` (`docker-compose.yaml`).

## Lokal starten

```bash
cd radish/game-server
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python manage.py runserver
```

Fuer die Werkzeuge aus [Code-Qualitaet](#code-qualitaet) statt
`requirements.txt` die `requirements-dev.txt` installieren.

In `requirements.txt` hat jedes Paket eine feste Version, auch mitgebrachte wie
`urllib3`. Fehlt eins, bricht der Build des Images ab. Wie man ein Paket ergaenzt,
steht in [`radish/backend/README.md`](../backend/README.md), Abschnitt "Lokal
einrichten".

Danach ist die Instanz-API unter <http://localhost:8000/api/> erreichbar. Eine
Admin-Oberflaeche gibt es nicht: game-server hat keine eigenen Models, und die
API ruft nur das Backend auf.

Tests:

```bash
python manage.py test instances
```

## Log

Django schreibt dasselbe Zeilenformat wie die C-Server im Container, damit sich
`docker logs` einheitlich lesen und filtern laesst:

```
[2026-12-11T07:01:56.272Z][INFO   ][3f2a9c0e5b7d41e800000000000002a1][game-server][gunicorn.access]: 127.0.0.1 "POST /api/instances/game-instance-1/game/cancel/ HTTP/1.1" 204 0 731ms
```

Eingestellt wird es in [`config/log_config.py`](config/log_config.py) als
`dictConfig`-Dict, das Django und gunicorn ([`config/gunicorn_conf.py`](config/gunicorn_conf.py))
beide anwenden. Die Correlation-Id kommt von der Middleware
[django-guid](https://django-guid.readthedocs.io/) aus dem Header `X-Correlation-Id`
und geht in der Antwort zurueck. Die Stufe setzt `RADISH_LOG_LEVEL` (`debug`, `info`,
`warning`, `error`; sonst `info`). Mehr in [`docs/logging.md`](../../docs/logging.md).

## Ueber Docker

```bash
docker compose up --build game-server
```

Danach ist die Instanz-API unter <http://localhost:8090/api/> erreichbar, nur
vom eigenen Rechner aus (Port-Mapping auf `127.0.0.1`, siehe
[`docker-compose.yaml`](../../docker-compose.yaml)). Fuer einen Aufruf von Hand
ein Token holen wie das Backend:

```bash
TOKEN=$(curl -s -d grant_type=client_credentials -d client_id=radish-backend -d client_secret=radish-backend-dev-secret http://localhost:8081/realms/radish/protocol/openid-connect/token | jq -r .access_token)
```

```bash
curl -i -X POST -H "Authorization: Bearer $TOKEN" http://localhost:8090/api/instances/game-instance-1/game/cancel/
```
 Das
Image laeuft im Produktionsmodus (`RADISH_DEBUG=0`, gunicorn statt
`runserver`) und braucht `RADISH_SECRET_KEY`; Compose setzt dafuer einen
Entwicklungswert.

## Code-Qualitaet

Wie im Backend (siehe [`radish/backend/README.md`](../backend/README.md),
Abschnitt "Code-Qualität") pruefen neben den Tests drei Werkzeuge den Code,
mit denselben Regeln; dazu kommen Architekturtests, die mit den uebrigen Tests
laufen (siehe unten). Sie stehen in `requirements-dev.txt`, das
`requirements.txt` einbindet; das Image installiert nur `requirements.txt`.

```bash
pip install -r requirements-dev.txt
python manage.py test instances
mypy config instances
pylint config instances
scripts/lizard.sh
```

Alle vier sollen ohne Befund durchgehen. Es gibt noch keine CI und keine
pre-commit-Hooks: die Pruefungen werden vor dem Commit von Hand ausgefuehrt.

### Stil: Google Python Style Guide

Der Python-Code orientiert sich am
[Google Python Style Guide](https://google.github.io/styleguide/pyguide.html),
mit denselben bewussten Abweichungen wie im Backend (siehe dort, Abschnitt
"Stil: Google Python Style Guide"): Zeilenlaenge 120; Importe einzelner Namen
erlaubt (`from instances.domain.game_files import cancel_game`), aber immer
absolut; Docstrings keine Pflicht (weder fuer Module noch fuer Funktionen, ohne
`Args:`/`Returns:`-Abschnitte); Kommentare deutsch; Type Hints auch fuer lokale
Variablen und `Any` nur mit Grund; und wo Django, DRF oder unittest Namen
vorgeben, gelten diese. Die Werkzeuge pruefen davon nur einen Teil; der Rest
ist Sache des Reviews.

### Typpruefung mit mypy

Konfiguration: [`mypy.ini`](mypy.ini), mit den Plugins von `django-stubs` und
`djangorestframework-stubs`. Geprueft wird gegen Python 3.12, die Version des
Images (`docker/game-server/Dockerfile`).

- **Strikt:** jede Funktion hat vollstaendige Type Hints fuer Parameter und
  Rueckgabe.
- **Lokale Variablen** sind ebenfalls annotiert; Variablen von Schleifen,
  `with` und Tuple-Zuweisungen werden dafuer in einer eigenen Zeile davor
  deklariert (`code: str` vor `for code in codes:`). Ausgenommen sind nur
  Comprehension-Variablen, `except ... as e` und Lambda-Parameter. mypy kann
  das nicht erzwingen -- es ist eine Konvention, die beim Review geprueft wird.
- **Kein `Any` ohne Grund:** strukturierte Daten bekommen einen `TypedDict`
  (etwa `GameStartFile` fuer `spielstart.json`), Pruefungen, die einen Typ
  sicherstellen, einen `TypeGuard` (`valid_access_codes`). `cast(...)` und
  `# type: ignore[...]` nur mit Kommentar, warum.

### Statische Analyse mit pylint

Konfiguration: [`.pylintrc`](.pylintrc), mit `pylint-django`.

- Zeilenlaenge hoechstens **120** Zeichen, Docstrings sind keine Pflicht.
- Abgeschaltet, weil es DRF-Muster sind: `abstract-method` und
  `too-many-ancestors`.
- Alles andere ist an. Ausnahmen an einzelnen Stellen stehen als
  `# pylint: disable-next=<meldung>` (bzw. `disable=` oben in der Datei) mit
  einer Begruendung in der Zeile darueber -- etwa fuer die Mock-Parameter der
  `@mock.patch`-Dekoratoren in `instances/tests/interfaces/`.

### Komplexitaet mit lizard

Aufruf und Grenzwerte: [`scripts/lizard.sh`](scripts/lizard.sh); lizard hat
keine Konfigurationsdatei. Je Funktion hoechstens **CCN 5**, **500 Zeilen** und
**6 Parameter**, keine Erweiterungen, Migrationen ausgenommen. Wird eine
Funktion zu komplex, wird sie in kleine Pruef- oder Hilfsfunktionen
aufgeteilt (z.B. `_start_request_error` mit der Tabelle `_START_CHECKS`), ohne
das Verhalten zu aendern.

### Architektur mit PyTestArch

Die Architekturregeln stehen als Tests in
[`instances/tests/architecture/test_architecture.py`](instances/tests/architecture/test_architecture.py)
und laufen mit `python manage.py test instances` -- wie im Backend mit
[PyTestArch](https://github.com/zyskarch/pytestarch), ohne pytest. Regeln:
`models` importiert weder `domain` noch `interfaces`, und `domain` importiert
nicht `interfaces` (die Endpunkte rufen die Logik auf, nicht umgekehrt).
