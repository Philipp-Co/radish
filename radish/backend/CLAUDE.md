# CLAUDE.md — radish/backend

Django 5.2 mit DRF und Channels (daphne). Zwei Apps: `api` (Matchmaking, Armeen,
Katalog, Prüfung der Keycloak-Tokens, Aufrufe an die Spielinstanzen, WebSocket-Brücke zum Spielserver)
und `web` (liefert das Frontend unter `/`, seine Laufzeit-Konfiguration unter
`/config.json` und den Wasm-Client unter `/wasm/` aus).
Ausführlich: `README.md` in diesem Verzeichnis.

## Befehle

Alles aus `radish/backend/`, Python 3.14:

```bash
python3.14 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
docker compose up -d backend-db                              # Postgres auf localhost:5433
python manage.py test api web
python manage.py test api.tests.interfaces.player.test_army_crud   # ein Modul, Klasse oder Methode
mypy api config web
pylint api config web
scripts/lizard.sh
python manage.py makemigrations api
```

Alle vier Prüfungen müssen ohne Befund durchgehen (CI). Die Tests legen eine eigene
Testdatenbank in derselben Postgres an; das Schema `radish` muss dafür in `template1`
stehen (das Compose-Init-Skript legt es an, die CI per `psql`). Die Tests unter `web/`
brauchen keine Datenbank.

## Architektur

```
api/models  ←  api/domain  ←  api/interfaces/{admin,player,servers,public,auth,<modul>}
```

Durchgesetzt von den Tests unter `api/tests/architecture/` (PyTestArch): nicht nach
oben importieren; `admin`, `player` und `servers` importieren einander nicht — was mehrere
brauchen, gehört nach `domain/` (z.B. `games.ending.end_started_game`); `auth` importiert keinen
dieser Bereiche; `public` und die drei importieren einander nicht. Jedes Subsystem hat dort ein eigenes
Verzeichnis mit seinem Namen (`news/test_architecture.py`, mit Views dazu `news/test_permissions.py`), auch die Bereiche `admin`, `player`, `servers`, `public` und
`auth`; Regeln ohne Subsystem, etwa die Schichten, liegen in `gemeinsam/`, Helfer in `helpers.py`
und `permission_helpers.py`. Eine neue Regel ist
eine neue Testmethode im Verzeichnis ihres Subsystems, nie in einer Sammeldatei.

- **Neue Subsysteme** liegen je Schicht in einem eigenen Ordner: `api/models/<modul>/`, `api/domain/<modul>/`,
  `api/interfaces/<modul>/` (ADR 6), nie unter `api/<modul>/` und ihre Views nie unter `interfaces/{admin,player,public}/`.
  Vorbild: `social`, `news`. Direkt unter `api/` kommt kein Paket dazu (Architekturtest). URL und Rolle folgen dem
  Bereich (`/api/client/…`, `/api/admin/…`, `/api/public/…`); die Rollenklasse importiert das Modul von dort.
- Die Bereiche `admin`, `player` und `servers` haben `views/`, `roles/`, `serializers/`. Rollen sind
  Keycloak-Realm-Rollen: „Player“ → `/api/client/…` und `ws/`, „Radish-Admin“ →
  `/api/admin/…`, „Technischer-User-Server“ → `/api/servers/…`. Jeder Bereich verlangt
  dazu den Client, der das Token angefordert hat (Klaim `azp`): `radish-web` für Player
  und Admin, `radish-game-server` für die Server (`auth/roles/realm_roles.has_role`,
  ADR 2). Der Testnutzer
  `radish-admin` hat **nur** Radish-Admin, nicht Player. Jede DRF-View nennt
  `permission_classes = [IsAuthenticated, Has…Role]` ihres Bereichs selbst; ohne greift
  nur der Standard `IsAuthenticated`. Das prüft jedes Subsystem
  selbst in `api/tests/architecture/<subsystem>/test_permissions.py`, dort stehen seine URL-Bereiche mit ihrer Rolle.
  Fehlt die Datei, schlägt `gemeinsam/test_routen.py` fehl.
- Einzige Ausnahme von der Rollenpflicht ist `public` (ADR 4): `/api/public/<subsystem>/…` liest jeder ohne
  Anmeldung. Jede View dort setzt `authentication_classes = []` und `permission_classes = [AllowAny]`, bietet nur
  GET an und liefert nur, was zur Veröffentlichung bestimmt ist. Rechte und Methoden prüft die
  `test_permissions.py` des Subsystems.
- `social` (Freundesystem) ist in sich abgeschlossen (ADR 3): `api/domain/social/` importiert
  aus `api` nur `api.domain.errors` und `api.models.social`, und nichts sonst unter `domain/`
  importiert `social` (beides Architekturtests). Was es von außen braucht, beschreibt es als abstrakte Klasse
  (`SocialSearch`, `LobbyGateway`); die Umsetzung liegt in `api/interfaces/social/` und wird beim Aufruf
  hereingereicht. Dieser Bereich hat keine eigene Rolle: er importiert `HasPlayerRole` und
  `request_player` aus `interfaces/player`, nie umgekehrt, und liegt unter `/api/client/…`.
  `social` rechnet mit Ids (`social.User.id` = `Player.id`, kein Fremdschlüssel); Kennung und
  Namen ergänzt `interfaces/social/identities.py`. Wer Player löscht, muss dort mit aufräumen.
  Wer ein Spiel in der Lobby löscht, zieht in der Interface-Schicht seine Einladungen zurück
  (`LeaveGameView`, `ServerView`); eine Einladung gilt über `lobby_id` nur für ihr eines Spiel.
  Hinweise an den anderen Spieler verschicken die Views über `interfaces/social/notices.py`, in derselben Transaktion
  wie die Aktion; `domain/social/` weiß davon nichts.
- `wanted` („Radish sucht“) ist ebenso abgeschlossen: `api/domain/wanted/` importiert aus `api` nur
  `api.domain.errors`, `api.domain.caching` und `api.models.wanted`, und nichts sonst unter `domain/` importiert `wanted`
  (beides Architekturtests). Admin- und Leseseite geben einen Beitrag gleich aus (`posts.post_document`).
- `news` ist ebenso abgeschlossen und liegt in `api/{models,domain,interfaces}/news/` (ADR 6). Es importiert aus `api` nur `api.domain.errors`, `api.domain.caching` und in `interfaces/`
  `HasAdminRole`; nur `api/models/__init__.py` und `interfaces/urls.py` importieren es (Architekturtests). URLs und
  Rechte folgen den Bereichen (`/api/public/news/`, `/api/admin/news/`).
- `impressum`, `datenschutz` und `lizenzen` sind drei Module derselben Bauart, die auch einander nicht kennen
  (Architekturtests); ähnlicher Code bleibt deshalb doppelt. `impressum` und `datenschutz` haben höchstens eine Zeile
  (Id 1), nie Gespeichertes ist leer, `PATCH` ändert nur die genannten Felder. `lizenzen_license` steht in den Startdaten
  (`scripts/db-dump-seed.sh`).
- `forum` ist ebenso abgeschlossen (Architekturtests) und liegt in `api/{models,domain,interfaces}/forum/` (ADR 6). Es hat einen eigenen
  URL-Bereich (ADR 8): `/api/forum/…` verlangt „Player“ **oder** „Admin-Forum“ (`HasForumRole`, beide über `radish-web`),
  `/api/forum/admin/…` nur „Admin-Forum“ (`HasForumAdminRole`); „Radish-Admin“ genügt für keines von beiden,
  der Testnutzer `forum-admin` hat nur „Admin-Forum“. Benutzer kennt es nur als Id und Name (`AuthorIdentity`, aus
  `interfaces/forum/request_author.py`); `forum_author.id` = `Player.id`, kein Fremdschlüssel. Die Spieler-Id steht in
  keiner Antwort, stattdessen `is_author`. Funktionen `…_own_…` prüfen die Autorschaft, die übrigen sind für Forum-Admins.
  Gesperrt wird in der Reihenfolge Autor, Topic, Thread, Post. `forum_topic`, `forum_rule`, `forum_consequence` und `forum_rules_intro`
  stehen in den Startdaten (`scripts/db-dump-seed.sh`), Threads, Posts und Autoren nie. Regeln und Konsequenzen sind zwei unabhängige
  Listen mit denselben Abläufen (`domain/forum/numbered_entries.py`, das Model ist ein Parameter). Ihre Nummer vergibt der Forum-Admin:
  vergeben ist sie ein `Conflict`, nach dem Löschen rückt nichts auf. Titel, Texte und Namen kommen nie ins Log.
  Anhänge an Posts (`forum_attachment`) sind PNGs, immer neu kodiert (siehe „Hochgeladene Bilder“). Posts nennen nur die Ids der Anhänge; Abfragen über
  Posts laden nie `data`. Wer an einem Post etwas ändert, sperrt ihn über `domain/forum/post_locks.py`. Die Liste der Topics ist
  gecacht und zählt offene Threads: Wer deren Zahl ändert, verwirft `TOPICS_AREA`.
- `armies`: Die Pflege des Armeekatalogs (Spezies, Einheitentypen, Profile, Waffen, Ausrüstung) liegt in `api/interfaces/armies/` und
  hat einen eigenen URL-Bereich (ADR 8): `/api/armies/admin/catalog/…` verlangt „Admin-Armee“ (`HasArmyAdminRole`, über `radish-web`);
  „Radish-Admin“ genügt nicht, der Testnutzer `armee-admin` hat nur „Admin-Armee“. Sie importiert weder `admin` noch `player` noch
  `servers` (Architekturtest). Abläufe und Models liegen wie die der Armeen in `domain/armies/` und direkt unter `models/`. Die Views der
  Spieler (`/api/client/armies/`, `/api/client/catalog/`) bleiben in `interfaces/player/`, Einheitenbilder bei „Radish-Admin“.
- `fraktionen` (Seiten der Fraktionen mit Banner, Texten und Arsenal) ist ebenso abgeschlossen (Architekturtests) und liegt in
  `api/{models,domain,interfaces}/fraktionen/` (ADR 6), mit eigenem URL-Bereich (ADR 8): `/api/fraktionen/…` verlangt „Player“ **oder**
  „Admin-Fluff“ (`HasFraktionenRole`), `/api/fraktionen/admin/…` nur „Admin-Fluff“ (`HasFluffAdminRole`), beide über `radish-web`; der
  Testnutzer `fluff-admin` hat nur „Admin-Fluff“. Die Werte kommen aus `domain/armies/catalog.py`, Texte und Bilder aus
  `fraktionen_article`. Nur `interfaces/fraktionen/presentation.py` kennt beide Seiten und verbindet sie über die Namen: kein
  Fremdschlüssel, ein Artikel ohne passenden Katalogeintrag erscheint nicht. Was eine Einheit tragen kann, sagt allein `catalog.py`
  (Erlaubnis, Slots des Profils, Höchstzahl der Einheit). `image_id` wechselt mit jedem Bild und ist der ETag; Listen laden nie
  `image`. Eine Ratenbegrenzung gibt es bewusst nicht.
- **Der Armeekatalog ist gecacht** (`species_names`, `species_catalog`): Wer einen Eintrag ändert, ruft danach
  `domain/armies/catalog.catalog_changed` auf, wie `catalog_views.py` und `remove_entry`.
- **Katalogeinträge löschen** (Spezies, Einheitentyp, Profil, Waffe, Ausrüstung) geht nur über
  `domain/armies/catalog_removal.remove_entry`, auch wenn Armeen sie benutzen: was auf den Eintrag verweist, verschwindet mit
  ihm, mit einer Spezies ihre Armeen. `PROTECT` an den Models bleibt als Netz. Spiele fasst es nicht an; steckt eine Armee der
  Spezies in einem, ist es ein `Conflict`. Eine neue Tabelle, die auf den Katalog verweist, kommt dort in `_DEPENDENTS`. Gespeicherte
  Armeen werden nach einer Änderung am Katalog nicht erneut geprüft, auch unvollständige Einheiten treten an. `armies/saving.py` prüft
  die Fremdschlüssel am Ende selbst: Django täte es erst beim Commit, und der Spieler bekäme 500 statt 409.
- **Hochgeladene Bilder** neuer Subsysteme sind PNGs und gehen nur durch `clean_png` in `domain/images.py`; nur diese Datei
  importiert Pillow. Neben `domain/errors.py` und `domain/caching.py` ist sie der einzige gemeinsame Baustein, den auch
  abgeschlossene Module importieren (ADR 11). Neu kodiert wird außerhalb der Transaktion und ohne Datenbankverbindung (`release_connection`): es dauert,
  und der Pool hat nur 10. Höchstens zwei zugleich über alle Subsysteme, wer 5 s wartet, bekommt `Busy`.
- **Ratenbegrenzung** (ADR 9): `throttle_classes` an der einzelnen View, nie global, nur für das, was dauerhaft Platz oder viel
  Rechenzeit kostet. Die Klassen liegen in `interfaces/<modul>/throttles.py`, ihr `scope` beginnt mit dem Modul. Vorbild:
  `interfaces/forum/throttles.py`. Tests dazu leeren in `setUp` den Cache, sonst zählen sie einander mit.
- **Cache** (ADR 12): Selten geänderte Dokumente gehen in der domain durch `cached` in `domain/caching.py`; nur diese Datei benutzt
  `django.core.cache`, und niemand `cache_page` (Architekturtest): Es antwortete vor der Prüfung von Token und Rolle. Jede Funktion, die gecachte Daten
  ändert, ruft `invalidate` mit ihrem Bereich auf, sonst bleibt der alte Stand bis zu 30 Tage stehen; Bereiche beginnen mit dem
  Subsystem (`forum.rules`). Gespeichert wird nur, was für jeden Leser gleich ist, Schlüssel nie ungeprüft aus der Anfrage. Dauern:
  `RADISH_CACHE_…`, Defaults in `config/cache_config.py`. Tests laufen ohne diesen Cache (`config/test_runner.py`); wer ihn testet,
  nimmt `override_settings(CACHES=cache_config.CACHES)`, leert `caches["pages"]` in `setUp` und führt `on_commit` mit
  `captureOnCommitCallbacks(execute=True)` aus.
- `notifications` (Hinweise an Spieler) liegt wie `social` in `api/{models,domain,interfaces}/notifications/` und
  kennt kein anderes Subsystem. Andere verschicken mit
  `api.domain.notifications.notifications.notify`, aber nur aus ihrer Interface-Schicht, nie aus `domain/` (beides
  Architekturtests). `sender` ist das verschickende Subsystem oder seine Komponente, z.B. `social.chat`, nie ein Spieler; wer was
  getan hat, steht im `payload` (ADR 7). Jedes Subsystem führt seine Absender und Ereignisse als Enumerationen (Vorbild:
  `NoticeSender` und `NoticeEvent` in `interfaces/social/notices.py`). `receiver` ist eine `Player.id` (kein Fremdschlüssel).
  Je Empfänger und Absender wartet höchstens ein Hinweis (Eindeutigkeit in der Tabelle): `notify` bekommt nur Ereignis und Spielername
  und zählt sie im `payload` zusammen (`domain/notifications/message.py`), einem Text mit JSON nach
  `schema/notification-payload.schema.json`. Ein neues Ereignis kommt auch ins Schema. Als Nachricht passen
  höchstens 1024 Byte (`--websocket-max-message-size` von daphne, gilt auch ausgehend); die ältesten Einträge fallen sonst heraus und
  zählen in `omitted`. `notify` sperrt die Zeile und steht deshalb am Ende der Transaktion. Auf
  die Tabelle greift nur `notifications.py` zu; der Inhalt eines Hinweises kommt nie ins Log.
- Chat: Die Tabelle hält nur, was der Empfänger noch nicht bestätigt hat (`chats/<id>/received/`), höchstens 64
  Nachrichten je Empfänger; Lesen löscht nichts, den Verlauf hält der Browser. `chat.send` sperrt beide User
  (`lock_pair`), sonst hielte die Grenze nicht. Texte von Chatnachrichten kommen nie ins Log, auch nicht auf
  `debug`; auf die Tabelle greift nur `domain/social/chat.py` zu.
- Angemeldet wird nur im Frontend (PKCE, Client `radish-web`). Das Backend ist
  Resource-Server: `interfaces/auth/` prüft die Keycloak-Tokens (HTTP und WebSocket)
  und hat keine Views. `radish-backend` ist nur Service-Account (Client-Credentials,
  ohne Browser-Flow); `RADISH_KEYCLOAK_CLIENT_SECRET` ist ohne `RADISH_DEBUG=1` Pflicht.
- Geschäftslogik gehört nach `domain/`, Views und Serializer lesen nur ein, bestimmen
  den Spieler (`player/views/request_player.py`) und geben aus. Vorbilder:
  `domain/games/matchmaking.py`, `domain/armies/`, `domain/maps/`. Fachliche Fehler wirft
  die domain als `DomainError` (`domain/errors.py`: `Invalid` 400, `Forbidden` 403,
  `NotFound` 404, `Conflict` 409, `ServiceFailed` 502, `Busy` 503, optional mit `field`);
  `interfaces/exception_handler.py` macht daraus `{"detail": …}` bzw. `{"<feld>": […]}`.
  Ein DomainError in einer Transaktion rollt sie zurück. Die domain importiert kein DRF
  und kein `django.http` (Architekturtest).
- Ein Model je Datei unter `api/models/`, ein Testmodul je Thema unter `api/tests/`
  (gegliedert wie `interfaces/`, `domain/`, `models/`).
- `api/interfaces/player/views/consumers.py` (`EchoConsumer`, Route `ws/echo/`): die
  UDP-Brücke zum Spielserver. Setzt vor jedes Kommando den geheimen Zucchini-Code und die
  Spieler-Id (`api/domain/servers/access.py`); parst kein Protobuf.
- `api/domain/servers/instance_client.py`: Start (synchron) und Abbruch eines Spiels an
  der Instanz-API in `radish/game-server/`; das Startdokument folgt
  `radish/game/schema/spielstart.schema.json`. Änderungen an der Instanz-API betreffen
  beide Seiten. Jeder Aufruf trägt ein Token aus `api/domain/servers/service_token.py`
  (Client-Credentials mit `radish-backend`, Rolle „Technischer-User-Backend“, je Prozess
  zwischengespeichert).
- **Log:** dasselbe Zeilenformat wie game-server und C-Server
  (`[zeitstempel][loglevel][correlation-id][backend][logger-name]: text`), gebaut aus dem
  `logging`-Paket in `config/log_config.py` — einer Kopie der Datei im game-server, beide
  zusammen ändern. Die Correlation-Id setzt die Middleware `django_guid` aus dem Header
  `X-Correlation-Id`; nicht selbst nachbauen. `instance_client.py` gibt sie an die
  Instanz-API weiter. Gemeldet wird mit `logging.getLogger(__name__)`, nie mit `print`.
  Stufe aus `RADISH_LOG_LEVEL`. Daphnes Zugriffszeilen bleiben in seinem Format; im
  WebSocket-Consumer gibt es keine Id. Überblick in `docs/logging.md`.
- `api/domain/{sprites,tiles,effects}/document.py` erzeugen die `sprite.json`,
  `tile.json`, `effect.json` für den Client nach `radish/client/schema/*.schema.json`;
  `web/interfaces/sprite_views.py` ergänzt damit das Asset-Manifest. Die Tests prüfen die
  Dokumente gegen dieselben Schemas — eine Formatänderung betrifft auch die Leser im
  Client.
- `api/models/terrain_code.py` spiegelt die Tile-Typen des Spiels (`RAD_TileType_t`) und
  das Enum `"gelaende"` im Spielstart-Schema.
- Karten (`GameMap`, ein `GameMapTile` je Feld mit `TerrainType`, Höhe `z` und
  Siegfeld): schreiben unter `/api/admin/maps/`, lesen auch unter `/api/client/maps/`,
  jeweils über den Namen. Format, Prüfung und Speichern liegen in `api/domain/maps/`;
  `rules.py` spiegelt die Regeln, mit denen das Spiel eine Welt lädt
  (`game/src/serialization/world_definition.c`, `world.schema.json`). Der Host nennt
  die Karte beim Start (`client/game/start/`, `{"map": <name>}`); sie geht als `welt`
  (Weltdefinition, `api/domain/maps/world.py`) im Startdokument an die Instanz.

## Datenbank

- Migrationen enthalten nur Schema, keine Daten. Das Backend läuft als `radish_app` und
  prüft nur `migrate --check`. Migriert wird als `radish_owner` mit
  `DJANGO_SETTINGS_MODULE=config.settings_migrate … migrate --skip-checks` (wie
  `docker/backend-migrate/entrypoint.sh`). Gegen die Compose-DB deshalb mit
  `RADISH_DB_USER=radish_owner RADISH_DB_PASSWORD=radish-owner-dev`, sonst fehlen
  `radish_app` die Rechte auf neuen Tabellen. Für Wegwerf- und Testdatenbanken reicht der
  Standardbenutzer `radish`.
- Verbindung über `RADISH_DB_NAME`, `_USER`, `_PASSWORD`, `_HOST`, `_PORT`, `_SCHEMA`
  (`config/database.py`, Standard: `radish`@`localhost:5433`, Schema `radish`).
- Startdaten (Kataloge samt aller Bilder als `bytea`) kommen aus
  `seed.sql` in der Repo-Wurzel, das nicht im Repo liegt (`.gitignore`):
  `DJANGO_SETTINGS_MODULE=config.settings_migrate python manage.py seed [--table …]` lädt
  nur in leere Tabellen. Eine neue Katalog-Tabelle muss in `scripts/db-dump-seed.sh`
  eingetragen werden. `seed.py` erkennt nur `COPY` mit ungequoteten Spaltennamen —
  reservierte Namen wie `position` als Feldnamen in Katalogmodellen vermeiden; ebenso
  Fremdschlüssel im Kreis zwischen Katalogtabellen.

## Stil

Google Python Style Guide mit Abweichungen (Details in `README.md`):

- Zeilenlänge 120; Importe einzelner Namen erlaubt, aber immer absolut.
- Docstrings im Google-Stil (`Args:`/`Returns:`/`Raises:`) an jeder öffentlichen Klasse
  und Funktion, auch in Testhelfern; private (`_name`) bekommen keinen, ihr Name sagt, was
  geschieht. Ausgenommen: HTTP-Methoden der Views, `setUp`/`tearDown`, `Meta`,
  Testmethoden. Module brauchen keinen. Kommentare und Docstrings deutsch, in ASCII.
- **Type Hints überall, auch für jede lokale Variable.** Schleifen-, `with`- und
  Tupel-Variablen in einer eigenen Zeile davor deklarieren (`unit: Unit` vor
  `for unit in …`). Strukturierte Daten als `TypedDict`.
- `Any`, `cast(...)` und `# type: ignore[code]` nur mit Begründungskommentar
  (`# Any: <Grund>`). pylint-Ausnahmen nur als `# pylint: disable-next=<meldung>` mit
  Begründung in der Zeile darüber.
- lizard: höchstens CCN 5, 6 Parameter je Funktion — zu komplexe Funktionen in kleine
  Prüf-/Hilfsfunktionen aufteilen (`_check_joinable`).

Tests ersetzen Keycloak-Tokens und Aufrufe an die Instanzen; gemeinsame Helfer,
Testkatalog und Basisklassen in `api/tests/helpers.py`, `army_test_case.py`,
`game_test_case.py`, für `web/` in `web/tests/helpers.py` (`ServingTestCase`).
