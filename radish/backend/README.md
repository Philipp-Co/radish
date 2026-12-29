# radish-backend

Django-Backend für radish: Matchmaking-API, Armeen und Katalog, Prüfung der Keycloak-Tokens,
die technische Schnittstelle zu den Spielinstanzen und der WebSocket, über den
der Browser mit dem Spielserver spricht. Außerdem liefert es das Frontend
(`/`) und den Wasm-Client (`/wasm/`) aus. Wie das Backend mit den übrigen
Teilen zusammenspielt, steht im [Root-README](../../README.md).

## Aufbau

Der Code ist nach Verantwortlichkeit gegliedert: Schnittstellen, Geschäftslogik
und Datenbankmodelle liegen getrennt, und innerhalb der Schnittstellen hat jeder
Bereich ein eigenes Verzeichnis.

Ein neues Subsystem bekommt in jeder Schicht, die es braucht, einen eigenen Ordner:
`api/models/<modul>/`, `api/domain/<modul>/` und `api/interfaces/<modul>/`
([ADR 6](../../docs/adrs/adr_6_module-auf-die-schichten-verteilen.md)). Vorbilder sind
`social` und `news`. Direkt unter `api/` kommt kein Paket dazu; das prüft ein Architekturtest.

```
api/
  interfaces/            HTTP- und WebSocket-Schnittstellen
    urls.py, routing.py  URLs (HTTP) und WebSocket-Routen
    exception_handler.py fachliche Fehler (domain/errors.py) -> HTTP-Antwort
    admin/               Adminbereich (Rolle "Radish-Admin" über radish-web), /api/admin/...; DELETE admin/chats/
                         löscht alle Chatnachrichten, admin/wanted/ pflegt die Beiträge von „Radish sucht“
    player/              Spieler (Rolle "Player" über radish-web), /api/client/... und ws/
    public/              ohne Anmeldung und nur lesend (ADR 4), /api/public/<subsystem>/...: die Beiträge von
                         „Radish sucht“ (public/wanted/)
    servers/             Spielinstanzen (Rolle "Technischer-User-Server" über radish-game-server), /api/servers/...
    social/              Freundesystem (Rolle "Player"), ebenfalls /api/client/...; verbindet domain/social/ mit
                         Spielern und Matchmaking: setzt dessen abstrakte Klassen um (search.py, lobbies.py)
                         und übersetzt Ids in Kennung und Name (identities.py). Eine Chatnachricht, eine Einladung,
                         eine neue Freundschaftsanfrage und deren Bestätigung lösen einen Hinweis beim anderen
                         aus (notices.py: Absender, Ereignisse und Gültigkeit)
    notifications/       Zustellung der Hinweise über ws/notifications/?token=… (Rolle "Player"): solange die
                         Verbindung steht, sieht das Backend alle 2 s nach und schickt je Hinweis ein JSON mit
                         sender und payload; payload ist selbst JSON als Text (schema/notification-payload.schema.json)
    news/                GET public/news/ liefert die veröffentlichten News seitenweise zu 20; admin/news/ pflegt
                         alle, auch geplante (published_at in der Zukunft)
    forum/               Forum unter /api/forum/... (Rolle "Player" oder "Admin-Forum", ADR 8): Topics und die Regelseite lesen, Threads
                         und Posts schreiben, eigene ändern und löschen, solange der Thread offen ist. request_author.py macht aus dem Player des
                         Tokens Id und Name für domain/forum/. Listen kommen seitenweise zu 20 mit ?page=,
                         geschlossene Threads mit ?closed=1. forum/threads/newest/ liefert für den Hub die drei
                         neuesten offenen Threads aus allen Topics. forum/admin/... (nur "Admin-Forum") pflegt Topics
                         und die Regelseite, schließt, öffnet und verschiebt Threads und löscht fremde Beiträge.
                         Die Regelseite besteht aus rules/ und consequences/, zwei Listen mit frei vergebener, je Liste
                         eindeutiger Nummer, und dem freien Text rules/intro/ (leer, solange keiner gespeichert ist).
                         Bilder hängt der Autor einzeln an seinen Post, POST posts/<id>/attachments/ (multipart, "file",
                         PNG bis 5 MB): eines je Anfrage, weil daphne nach 25 s abbricht und das Neukodieren dauert. Ein Post
                         nennt unter attachments nur die Ids, das Bild liefert attachments/<uuid>/, mit der Id als ETag.
                         throttles.py begrenzt das Hochladen je Benutzer, 10 je Minute und 100 je Tag (ADR 9)
    armies/              Pflege des Armeekatalogs unter /api/armies/admin/catalog/... (nur "Admin-Armee", ADR 8): Spezies,
                         Einheitentypen, Profile, Waffen, Ausrüstung. <art>/<id>/removal-impact/ sagt vor dem Löschen, wie
                         viele Armeen, Spieler und Spiele es trifft und was danach jeder tragen darf
    fraktionen/          Seiten der Fraktionen unter /api/fraktionen/... (Rolle "Player" oder "Admin-Fluff", ADR 8): factions/ listet
                         sie, factions/<name>/ liefert Text, Banner und Arsenal in einer Antwort, images/<uuid>/ ein Bild mit der
                         Id als ETag. presentation.py verbindet Armeekatalog und Artikel über die Namen. admin/articles/ (nur
                         "Admin-Fluff") pflegt Texte und Bilder; das Bild kommt einzeln mit PUT <id>/image/ (multipart,
                         "file", PNG, Banner bis 20 MB, sonst 5 MB)
    impressum/           GET public/impressum/, PATCH admin/impressum/ ändert nur die genannten Felder
    datenschutz/         ebenso für die Werte der Datenschutzseite: public/datenschutz/, admin/datenschutz/
    lizenzen/            GET public/lizenzen/, POST admin/lizenzen/, DELETE admin/lizenzen/<id>/
    auth/                Token-Prüfung (Keycloak-JWT, auch für den WebSocket), Realm-Rolle und Client (azp)
                         je Bereich: views/, roles/, serializers/
  domain/                Geschäftslogik ohne HTTP
    errors.py            fachliche Fehler (Invalid, Forbidden, NotFound, Conflict, ServiceFailed, Busy)
    images.py            Kodiert hochgeladene PNGs neu, damit nur Pixel und Transparenz gespeichert werden und nichts, was
                         in der Datei sonst noch steckt; wie errors.py für alle Subsysteme da (ADR 11)
    caching.py           Selten geänderte Dokumente zwischenspeichern und verwerfen; ebenfalls für alle da (ADR 12)
    games/               Matchmaking (erstellen, beitreten, starten, verlassen), Wahl von Armee und Punktelimit in
                         der Lobby (lobby.py) und Spielende
    armies/              Armeen: den Katalog lesen, samt dem, was jede Einheit tragen kann (catalog.py), seine Regeln,
                         speichern, Kosten laden, Passung und Sperre im Spiel; einen Katalogeintrag samt seiner
                         Verwendung in den Armeen löschen (catalog_removal.py)
    players.py           Player zum angemeldeten User, zu einem Namen und zu Ids
    social/              Freundesystem: Freundschaften (höchstens 100 je Spieler), Ignorieren, Einladungen, Chat.
                         In sich abgeschlossen (ADR 3):
                         kennt kein anderes Thema der domain; was es von außen braucht, beschreibt es als
                         abstrakte Klasse (SocialSearch, LobbyGateway)
    wanted/              Beiträge von „Radish sucht“: anlegen, ändern, löschen, als Dokument lesen; kennt ebenfalls
                         kein anderes Thema der domain
    notifications/       Hinweise an Spieler: notify nimmt ein Ereignis mit Gültigkeitsdauer auf. Je Empfänger und Absender
                         wartet höchstens ein Hinweis, er zählt, wer was wie oft getan hat (message.py);
                         sender ist das verschickende Subsystem, z.B. social.chat, nie ein Spieler (ADR 7),
                         read_notifications entnimmt höchstens 10 und löscht sie. Als JSON höchstens 1024 Byte (Grenze von daphne),
                         ältere Einträge fallen sonst heraus und werden nur gezählt. Kennt kein anderes Thema der
                         domain; nur notifications.py kennt die Tabelle, damit die Ablage austauschbar bleibt
    news/                News: anlegen, ersetzen, löschen, als Dokument lesen; kennt kein anderes Thema der domain,
                         ebenso wie die drei folgenden
    impressum/           Die Werte des Impressums (eine Zeile)
    datenschutz/         Ebenso für die Datenschutzseite, bisher nur Name und E-Mail des Datenschutzbeauftragten;
                         die Texte stehen im Frontend
    lizenzen/            Die Liste der Lizenzen; ihre Tabelle gehört zu den Startdaten
    forum/               Forum: Topics (topics.py), Regeln und Konsequenzen (numbered_entries.py, das Model sagt, welche Liste), der Text der
                         Regelseite (rules_intro.py), Threads (threads.py) und Posts (posts.py). Was nur der Autor darf, heißt
                         ..._own_..., das Gegenstück für Forum-Admins prüft keine Autorschaft. Von einem Benutzer kennt es nur Id und Name
                         (authors.py); die Id hat den Wert von Player.id, ohne Fremdschlüssel. Kennt kein anderes
                         Thema der domain. Gesperrt wird in der Reihenfolge Autor, Topic, Thread, Post (post_locks.py). Anhänge
                         (attachments.py) sind PNGs in der Datenbank, höchstens 5 je Post, neu kodiert von domain/images.py;
                         eine kleinere Fassung für die Vorschau gibt es nicht, das Verkleinern übernimmt das Frontend
    fraktionen/          Artikel: Text und Bild zu einer Fraktion, Einheit, Waffe oder Ausrüstung (articles.py,
                         article_images.py). Zugeordnet nur über eingetragene Namen; kennt den Armeekatalog nicht
    servers/             Aufrufe an die Spielinstanzen, Zugangscodes
    maps/                Karten: als Dokument lesen, nach den Regeln des Spiels prüfen, speichern
  models/                Datenbankmodelle, eine Datei je Model
  migrations/            Migrationen (generiert)
  management/            seed-Kommando (der Dump der Kataloge liegt als seed.sql in der Repo-Wurzel)
  tests/                 Tests, gegliedert wie interfaces/, domain/, models/
config/                  Settings, URLs, ASGI
web/                     Auslieferung von Frontend und Wasm-Client, gegliedert wie api/:
  interfaces/            URLs, die drei Views und die gemeinsame Auslieferung (serving.py)
  domain/, models/       angelegt, aber leer -- web hat keine Logik und keine Tabellen
  tests/                 Tests, gegliedert wie interfaces/
scripts/                 Hilfsskripte (lizard.sh)
```

## Chat

Die Tabelle `social_chat_message` ist ein Postfach, kein Archiv: Eine Nachricht liegt darin (im
Klartext) nur, bis ihr Empfänger sie bekommen hat. Den Verlauf hält allein der Browser. Nur
`domain/social/chat.py` greift auf die Tabelle zu.

- **Lesen löscht nichts.** `GET /api/client/chats/<id>/` liefert, was von diesem Spieler auf einen
  wartet, die älteste Nachricht zuerst; `GET /api/client/chats/` nennt, von wem etwas wartet. Eigene
  gesendete Nachrichten kommen nur als Antwort auf das Senden.
- **Erst die Bestätigung löscht:** `POST /api/client/chats/<id>/received/` mit `{"ids": […]}` entfernt
  genau die genannten Nachrichten dieses Absenders. So geht nichts verloren, wenn eine Antwort nicht
  ankommt; das Frontend bricht laufende Abfragen regelmäßig ab. Wiederholen schadet nicht.
- **Höchstens 64 Nachrichten warten auf einen Spieler**, von allen Absendern zusammen. Danach bekommt der
  Absender 409, und nichts wird gespeichert. Damit das auch bei gleichzeitigem Senden gilt, sperrt
  `chat.send` beide User (`users.lock_pair`).
- **Ignorieren** löscht, was vom Ignorierten noch wartet; neue Nachrichten von ihm werden mit 403 abgewiesen.
- `DELETE /api/admin/chats/` löscht alle wartenden Nachrichten aller Spieler.

Der Text einer Nachricht kommt nie ins Log. Ausnahme nur in der
Entwicklung: Mit `RADISH_DEBUG=1` und `RADISH_LOG_LEVEL=debug` schreibt Django jede
SQL-Abfrage samt Werten mit.

## Cache

Dokumente, die sich selten ändern, kann die domain mit [`api/domain/caching.py`](api/domain/caching.py) zwischenspeichern
([ADR 12](../../docs/adrs/adr_12_zwischenspeicher-als-baustein-der-domain.md)). Dahinter steht Djangos Cache-Framework im
Speicher des Prozesses: Nach einem Neustart ist er leer, und er stimmt nur, solange das Backend ein Prozess ist.

- **Token und Rolle prüft weiter jede Anfrage.** Der Cache ersetzt nur die Abfragen der domain. `cache_page` an einer View
  antwortete vor dieser Prüfung.
- **Eine Änderung ist sofort sichtbar.** Jede Funktion, die etwas ändert, verwirft ihren Bereich nach dem Commit. Die Dauern
  unten sind nur ein Netz.
- **Wer am Code vorbei schreibt** (`manage.py seed`, `psql`), startet das Backend danach neu.

| Variable | Default | Was |
|---|---|---|
| `RADISH_CACHE_FORUM_RULES_SECONDS` | `2592000` (30 Tage) | Regeln, Konsequenzen und Text der Regelseite |
| `RADISH_CACHE_FORUM_TOPICS_SECONDS` | `2592000` | Liste der Topics |
| `RADISH_CACHE_WANTED_SECONDS` | `2592000` | „Radish sucht“ |
| `RADISH_CACHE_FACTIONS_SECONDS` | `2592000` | Seiten der Fraktionen |
| `RADISH_CACHE_NEWS_RESET_TIME` | `00:00` | Uhrzeit, zu der die News verfallen |
| `RADISH_CACHE_TIME_ZONE` | `Europe/Berlin` | Zeitzone dieser Uhrzeit |

Was gecacht wird und was es verwirft:

| Bereich | Inhalt | Verworfen durch |
|---|---|---|
| `forum.rules` | Regeln, Konsequenzen und Text der Regelseite, je ein Eintrag | jede Änderung an einem der drei |
| `forum.topics` | Liste der Topics mit der Zahl ihrer offenen Threads | jede Änderung an einem Topic; Threads anlegen, schließen, öffnen, verschieben und löschen |
| `wanted` | alle Beiträge von „Radish sucht“ | jede Änderung an einem Beitrag |
| `news` | die erste Seite der veröffentlichten News | jede Änderung an einem Eintrag; außerdem läuft sie ab, wenn der nächste geplante Eintrag erscheint, spätestens um `RADISH_CACHE_NEWS_RESET_TIME` |
| `armies.catalog` | die Namen aller Spezies und je Spezies ihr Katalog, für die Seiten der Fraktionen | jede Änderung am Armeekatalog (`catalog_changed`) |
| `fraktionen.articles` | je Fraktion ihre Artikel und die Ids aller Banner, nie die Bilder selbst | jede Änderung an einem Artikel oder seinem Bild |

Die Defaults stehen in [`config/cache_config.py`](config/cache_config.py). `0` Sekunden schalten den Cache eines Bereichs ab,
leer gilt wie nicht gesetzt, mit einem ungültigen Wert startet das Backend nicht.

## Lokal einrichten

Das Image läuft mit Python 3.14 (`docker/backend/Dockerfile`), lokal ebenso:

```bash
python3.14 -m venv .venv
source .venv/bin/activate      # fish: source .venv/bin/activate.fish
pip install -r requirements-dev.txt
```

`requirements.txt` enthält, was das Backend zur Laufzeit braucht (auch das
Image installiert nur diese Datei), `requirements-dev.txt` zusätzlich die
Werkzeuge aus [Code-Qualität](#code-qualität).

Jedes Paket im Image hat eine feste Version, auch die mitgebrachten, die nur ein
anderes Paket braucht
([ADR 10](../../docs/adrs/adr_10_abhaengigkeiten-fest-anpinnen.md)). Sie stehen in
`requirements.txt` in einem eigenen Block, geordnet nach dem Paket, das sie braucht. Wer ein
Paket ergänzt oder anhebt, trägt deshalb auch nach, was es mitbringt. Welche Versionen
das sind, zeigt ein Testlauf ohne Installation:

```bash
pip install --dry-run --ignore-installed -r requirements.txt   # Zeile „Would install …“
```

Fehlt eins, bricht der Build des Images mit `No matching distribution found for …` ab
(`docker/backend/Dockerfile`). Lokal fällt das nicht auf: dort holt pip es stillschweigend dazu.

Die Datenbank ist Postgres; lokal reicht der Container aus `docker-compose.yaml`,
er ist unter `localhost:5433` erreichbar (siehe `config/database.py`):

```bash
docker compose up -d backend-db
```

## Log

Das Backend schreibt dasselbe Zeilenformat wie der game-server und die C-Server, damit
sich die Logs aller Dienste gleich lesen und filtern lassen:

```
[2026-12-11T07:36:47.493Z][WARNING][92b28e4cfbd54c2db3efaf8db7608a95][backend][django.request]: Unauthorized: /api/client/games/
```

Eingestellt wird es in [`config/log_config.py`](config/log_config.py) als
`dictConfig`-Dict. Die Correlation-Id kommt von der Middleware
[django-guid](https://django-guid.readthedocs.io/) aus dem Header `X-Correlation-Id`,
geht in der Antwort zurück und beim Starten und Abbrechen eines Spiels an den
game-server weiter. Die Stufe setzt `RADISH_LOG_LEVEL` (`debug`, `info`, `warning`,
`error`; sonst `info`). Daphnes Zugriffszeilen bleiben in seinem eigenen Format. Mehr in
[`docs/logging.md`](../../docs/logging.md).

## Tests

```bash
python manage.py test api web
```

Die Tests laufen gegen eine eigene Testdatenbank in derselben Postgres-Instanz;
Keycloak und die Spielinstanzen werden nicht gebraucht (Tokens und Aufrufe an die
Instanzen sind in den Tests ersetzt). Die Tests unter `web/` brauchen keine
Datenbank und keinen Build: Frontend- und Wasm-Verzeichnis zeigen dort auf
temporäre Verzeichnisse mit eigenen Testdateien.

## Code-Qualität

Neben den Tests prüfen drei Werkzeuge den Code, jedes mit einer eigenen,
versionierten Konfiguration; dazu kommen Architekturtests, die mit den übrigen
Tests laufen (siehe [Architektur mit PyTestArch](#architektur-mit-pytestarch)).
Alle drei laufen aus `radish/backend/` über
`api config web` und müssen ohne Befund durchgehen. Die CI
([`.github/workflows/ci.yml`](../../.github/workflows/ci.yml), Job `backend`) fährt
sie bei jedem Push. Pre-commit-Hooks gibt es nicht: vor dem Commit werden die
Prüfungen von Hand ausgeführt.

```bash
python manage.py test api web
mypy api config web
pylint api config web
scripts/lizard.sh
```

### Stil: Google Python Style Guide

Der Python-Code orientiert sich am
[Google Python Style Guide](https://google.github.io/styleguide/pyguide.html):
Benennung, Importe, Fehlerbehandlung, Type Hints, Kommentare und Aufbau von
Funktionen folgen ihm, solange die Abschnitte unten nichts anderes festlegen.
Die Werkzeuge prüfen davon nur einen Teil; der Rest ist Sache des Reviews.

Bewusste Abweichungen:

- **Zeilenlänge 120** statt 80 Zeichen (`.pylintrc`).
- **Importe einzelner Namen** sind erlaubt, aus eigenem Code wie aus
  Bibliotheken (`from api.models import Game`,
  `from rest_framework.response import Response`) – statt nur Module zu
  importieren und überall `modul.Name` zu schreiben. Importe sind aber immer
  **absolut** (`from api.domain import …`, nie `from ..domain import …`).
- **Docstrings an öffentlichen Klassen und Funktionen**, im Google-Stil mit
  `Args:`, `Returns:` und `Raises:`, wie im Frontend die Kommentare an
  öffentlichen Schnittstellen. Öffentlich ist alles ohne `_` am Anfang, auch in
  den Testhelfern. Ausgenommen sind Methoden, deren Name das Framework vorgibt
  und deren Vertrag die Klasse beschreibt (HTTP-Methoden der Views,
  `setUp`/`tearDown`, `Meta`), Dunder-Methoden und Testmethoden.
- **Private Klassen und Funktionen** (mit `_`) bekommen keinen Docstring: ihr
  Name und die Namen ihrer Variablen sagen, was geschieht. Reicht das nicht,
  wird umbenannt oder zerlegt.
- Module brauchen keinen Docstring. Kommentare und Docstrings sind deutsch,
  in ASCII.
- **Type Hints** gehen über den Guide hinaus: auch jede lokale Variable ist
  annotiert, und `Any` braucht einen Grund (siehe unten).
- Wo Django, DRF oder unittest Namen vorgeben, gelten diese (etwa
  `setUp` oder `assertRejected` im Stil von `assertEqual`).

### Typprüfung mit mypy

Konfiguration: [`mypy.ini`](mypy.ini), mit den Plugins von `django-stubs` und
`djangorestframework-stubs`, damit mypy Models, QuerySets und Serializer
versteht.

- **Strikt:** Jede Funktion braucht vollständige Type Hints für Parameter und
  Rückgabe (`disallow_untyped_defs`, `disallow_incomplete_defs`).
- **Lokale Variablen** sind ebenfalls annotiert (`game: Game | None = ...`).
  Variablen von Schleifen, `with` und Tuple-Zuweisungen werden dafür in einer
  eigenen Zeile davor deklariert:
  ```python
  unit: Unit
  for unit in army.units.all():
      ...
  ```
  Ausgenommen sind nur Stellen, an denen Python keine Annotation erlaubt:
  Comprehension-Variablen, `except ... as e` und Lambda-Parameter. mypy kann
  das nicht erzwingen – es ist eine Konvention, die beim Review geprüft wird.
- **Kein `Any` ohne Grund.** Strukturierte Daten bekommen einen `TypedDict`
  (Spielstart-Dokument, Keycloak-Claims, validierte Serializer-Daten,
  Test-Payloads). `Any` bleibt nur, wo eine Framework-Signatur es vorgibt
  (etwa DRF `validate(attrs)` oder `*args/**kwargs`, die an Django
  durchgereicht werden) – dann mit einem Kommentar `# Any: <Grund>` darüber.
- `cast(...)` und `# type: ignore[...]` nur mit Fehlercode und Kommentar, warum.
  `warn_unused_ignores` meldet ein `type: ignore`, das nichts mehr unterdrückt.
- Die Versionen der Stubs sind auf Django 5.2 abgestimmt (siehe Kommentar in
  `requirements-dev.txt`).

### Statische Analyse mit pylint

Konfiguration: [`.pylintrc`](.pylintrc), mit `pylint-django`.

- Zeilenlänge höchstens **120** Zeichen.
- `missing-module-docstring` ist abgeschaltet: Module brauchen keinen
  Docstring. `missing-class-docstring` und `missing-function-docstring` sind
  noch abgeschaltet, bis der Bestand Docstrings an allen öffentlichen Klassen
  und Funktionen hat; bis dahin prüft das Review die Regel für neuen und
  geänderten Code.
- Abgeschaltet, weil es DRF-Muster sind: `abstract-method` (Eingabe-Serializer
  ohne `create`/`update`) und `too-many-ancestors` (generische Views und Mixins).
- Alles andere ist an. Eine Ausnahme an einer einzelnen Stelle steht als
  `# pylint: disable-next=<meldung>` (oder für eine ganze Datei als
  `# pylint: disable=<meldung>` oben) **mit einer Begründung** in der Zeile
  darüber, zum Beispiel für bewusst gleiche Feldlisten in Admin- und
  Spieler-Serializern (`duplicate-code`) oder die Mock-Parameter in Tests
  (`unused-argument`).

### Komplexität mit lizard

Aufruf und Grenzwerte: [`scripts/lizard.sh`](scripts/lizard.sh). lizard hat keine
Konfigurationsdatei, deshalb stehen die Grenzwerte im Skript und nur dort:

| Kennzahl | Grenze |
|---|---|
| zyklomatische Komplexität (CCN) je Funktion | höchstens 5 |
| Länge einer Funktion | höchstens 500 Zeilen |
| Parameter einer Funktion | höchstens 6 |

Keine Erweiterungen, Migrationen sind ausgenommen. Das Skript gibt nur
Warnungen aus und endet mit einem Exit-Code ungleich 0, sobald eine Grenze
überschritten ist.

Wird eine Funktion zu komplex, wird sie aufgeteilt – typischerweise in kleine
Prüf- oder Hilfsfunktionen (`_check_joinable`, `_validate_weapon`, ...), ohne das
Verhalten zu ändern. Ausnahmen per `# #lizard forgives` sind möglich, werden
bisher aber nicht genutzt.

### Architektur mit PyTestArch

Die Architekturregeln stehen als Tests unter
[`api/tests/architecture/`](api/tests/architecture/), je Subsystem in einem
Verzeichnis mit seinem Namen (`news/test_architecture.py`). Was keinem Subsystem
gehört, etwa die Schichten, liegt in `gemeinsam/`, gemeinsame Helfer in
`helpers.py` und `permission_helpers.py`. Ein Subsystem mit Views hat daneben eine
`test_permissions.py`: jede View verlangt die Rolle ihres URL-Bereichs, öffentliche lesen
nur (ADR 4). Fehlt sie, schlägt `gemeinsam/test_routen.py` fehl. Sie laufen mit `python manage.py test api` – nach dem Vorbild von ArchUnit für
Java, mit [PyTestArch](https://github.com/zyskarch/pytestarch). Trotz des Namens
braucht es kein pytest: eine Regel wirft bei einem Verstoß ein `AssertionError`,
das unittest als fehlgeschlagenen Test meldet, mit dem verbotenen Import in der
Meldung.

| Regel | Grund |
|---|---|
| `models` importiert weder `domain` noch `interfaces` | Schichten: nach unten importieren ist erlaubt, nach oben nicht |
| `domain` importiert nicht `interfaces` | Geschäftslogik kennt kein HTTP |
| `domain` importiert weder `rest_framework` noch `django.http` | Fehler wirft die domain als `DomainError`, die Antwort baut `interfaces/exception_handler.py` |
| `interfaces.admin`, `.player` und `.servers` importieren einander nicht | die Verantwortungsbereiche bleiben getrennt; was mehrere brauchen, gehört nach `domain/` (z.B. `games.ending.end_started_game`) |
| `interfaces.auth` importiert keinen dieser Bereiche | alle Bereiche nutzen auth, nicht umgekehrt |
| `domain.social` und `models.social` importieren aus `api` nur sich selbst und `domain.errors` | das Freundesystem ist in sich abgeschlossen (ADR 3); was es braucht, setzt `interfaces.social` um |
| kein anderes Thema unter `domain` importiert `domain.social` oder `models.social` | dieselbe Grenze von der anderen Seite, so entsteht kein Kreis |
| `interfaces.public` und die Bereiche `admin`, `player`, `servers` importieren einander nicht | der öffentliche Lesebereich (ADR 4) bleibt von den Bereichen mit Rolle getrennt |
| `domain.wanted` und `models.wanted` importieren aus `api` nur sich selbst und `domain.errors` | „Radish sucht“ hängt an keiner anderen Komponente |
| kein anderes Thema unter `domain` importiert `domain.wanted` oder `models.wanted` | dieselbe Grenze von der anderen Seite |
| direkt unter `api` liegen nur `models`, `domain`, `interfaces`, `migrations`, `management` und `tests` | außen die Schicht, darunter das Modul (ADR 6) |
| `models.news` und `domain.news` importieren aus `api` nur `news` selbst und `domain.errors`, `interfaces.news` dazu `HasAdminRole` | die News hängen an keiner anderen Komponente (ADR 6) |
| nur `api.models` und `interfaces.urls` importieren `news` | dieselbe Grenze von der anderen Seite |
| in `news` gilt `models` ← `domain` ← `interfaces`, die `domain` kennt kein HTTP | dieselben Schichten wie in `api` |
| `impressum`, `datenschutz` und `lizenzen` importieren aus `api` je nur sich selbst und `domain.errors`, ihre Interface-Schicht dazu `HasAdminRole` | drei abgeschlossene Module (ADR 6), die auch einander nicht kennen |
| nur `api.models` und `interfaces.urls` importieren diese drei | dieselbe Grenze von der anderen Seite |
| in jedem der drei gilt `models` ← `domain` ← `interfaces`, die `domain` kennt kein HTTP | dieselben Schichten wie in `api` |
| `models.forum` und `domain.forum` importieren aus `api` nur `forum` selbst, `domain.errors` und `domain.images` (ADR 11), `interfaces.forum` dazu `has_player_role`, `request_player` und `auth.roles.realm_roles` | das Forum hängt an keiner anderen Komponente (ADR 6); von einem Benutzer kennt es nur Id und Name |
| nur `api.models` und `interfaces.urls` importieren `forum` | dieselbe Grenze von der anderen Seite |
| `interfaces.armies` importiert weder `admin` noch `player` noch `servers` | die Pflege des Armeekatalogs hat eine eigene Rolle (ADR 8) und hängt an keinem dieser Bereiche |
| `models.fraktionen` und `domain.fraktionen` importieren aus `api` nur `fraktionen` selbst, `domain.errors` und `domain.images` (ADR 11), `interfaces.fraktionen` dazu `domain.armies.catalog`, `has_player_role` und `auth.roles.realm_roles` | die Fraktionen hängen nicht am Armeekatalog; nur die Interface-Schicht liest ihn |
| nur `api.models` und `interfaces.urls` importieren `fraktionen` | dieselbe Grenze von der anderen Seite |
| `domain.notifications` und `models.notifications` importieren aus `api` nur sich selbst und `domain.errors`, `interfaces.notifications` dazu `has_player_role` | die Notifications hängen an keiner anderen Komponente |
| außerhalb von `interfaces` importiert niemand die `notifications` | andere Subsysteme verschicken Hinweise nur aus ihrer Interface-Schicht, ihre domain bleibt unabhängig |
| `domain.notifications` importiert weder `rest_framework` noch `django.http` | wie überall in der domain |

Eine neue Regel ist eine neue Testmethode im Verzeichnis ihres Subsystems.

### Tests

Die Tests unter `api/tests/` sind wie der Code gegliedert und folgen denselben
Regeln (Type Hints, pylint, lizard). Gemeinsame Helfer, Testkatalog und
Basisklassen liegen in `api/tests/helpers.py`, `army_test_case.py` und
`game_test_case.py`. Die Tests
unter `web/tests/` sind ebenso gegliedert; ihre Grundlage ist
`ServingTestCase` in `web/tests/helpers.py`.
