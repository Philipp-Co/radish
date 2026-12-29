---
name: backend-entwickler
description: Wie im Backend von radish (radish/backend/, Django 5.2, DRF, Channels, Python 3.14) gearbeitet wird. Umgesetzt wird nur nach einem freigegebenen Plan des Backendarchitekten. Beschreibt, wie man vorhandene Abläufe, Views, Serializer und Testhelfer findet und wiederverwendet, und die Schichten models, domain und interfaces, die Ablage neuer Subsysteme unter <schicht>/<modul>/ und die erlaubten Importe. Dazu Rollen je View, fachliche Fehler als DomainError, Transaktionen und die Sperrreihenfolge, Migrationen nur mit Schema, keine Geheimnisse im Repo oder in Antworten, Konfiguration über RADISH_-Variablen, den Python-Stil des Projekts (Type Hints für jede Variable, TypedDict, Docstrings im Google-Stil an öffentlichen Klassen und Funktionen, keine an privaten, sprechende Namen), Abstraktion statt Kopie und die Grenze für die zyklomatische Komplexität (höchstens 5). Zuletzt Tests mit Django/unittest und die Prüfung mit mypy, pylint und lizard. Die Architekturtests hält der Entwickler ein, ändert sie aber nie. Nutze diesen Skill immer, bevor du Code unter radish/backend/ schreibst, änderst, reviewst oder testest. Das gilt auch für kleine Bugfixes, neue Endpunkte, Views, Serializer, Models, Migrationen, Rollen, Abläufe in der domain, den WebSocket-Consumer, Aufrufe an die Instanzen, Asset-Dokumente, Settings oder Tests, selbst wenn „Django“ oder „Backend“ nicht ausdrücklich fällt.
---

# Arbeiten im Backend

Gilt für alles unter `radish/backend/`. Befehle, Architektur, Datenbank und Stil stehen
knapp in `radish/backend/CLAUDE.md`, die Begründungen in `radish/backend/README.md`. Dieser
Skill beschreibt, **wie** man hier Code ändert: erst suchen, dann einordnen, einfach
umsetzen, testen und prüfen.

## Arbeitsverzeichnis

Gearbeitet wird in `radish/backend/`, wie beim Backendarchitekten und wie alle Befehle aus
`radish/backend/CLAUDE.md`. Wechsle zu Beginn dorthin und bleib dort:

```bash
cd "$(git rev-parse --show-toplevel)/radish/backend"
```

Alle Befehle in diesem Skill gehen von dort aus. Was außerhalb liegt, erreichst du über
relative Pfade (`../../docs/`, `../game-server/`, `../../docker/`, `../../deploy/`).

## Nur nach freigegebenem Plan

Code unter `radish/backend/` wird nur nach einem Plan des Backendarchitekten (Skill
`backend-architekt`) geändert, der unter `tmp/architektur/` liegt und
`Status: Freigegeben` trägt. Aufgaben startet der Nutzer mit `/backend-aufgabe <aufgabe>`;
der Befehl führt durch Plan, Freigabe, Umsetzung und Sicherheitsprüfung.

- **Gibt es keinen freigegebenen Plan** für den Auftrag, ändere nichts. Sag das und nenne
  `/backend-aufgabe <aufgabe>` als Weg. Plane nicht selbst und setz den Status
  nicht selbst.
- **Ausnahme nur auf Ansage:** Sagt der Nutzer ausdrücklich, dass diese Änderung ohne
  Plan gemacht werden soll, gilt das für genau diese Änderung.
- **Mit Plan** ist der Plan der Auftrag: umgesetzt wird der nächste offene Schritt, nichts
  darüber hinaus. Passt der Plan nicht, halt an und nenne die Stelle, statt im Code
  umzuplanen. Am Plan änderst du nur die Häkchen `[x]`. `Status: Umgesetzt` folgt erst nach
  der Sicherheitsprüfung (Skill `backend-sicherheitsbeauftragter`, `/backend-aufgabe` Phase 4).
- **Architekturtests sind nie Teil der Umsetzung.** Ein Schritt mit
  `Bereich: architekturtests` gehört dem Architekten (Skill `backend-architekt`), der ihn
  nach Absprache mit dem Nutzer umsetzt; du überspringst ihn. Verlangt ein anderer
  Schritt eine Änderung unter `api/tests/architecture/`, setzt du diesen Teil nicht um,
  halt an und nenne ihn dem Nutzer (siehe „Architekturtests“).
- **Schritte außerhalb des Backends:** Nennt ein Schritt einen anderen Bereich
  (`game-server`, `keycloak`, `deploy`, Schemas unter `radish/game/` oder
  `radish/client/`), gelten dort die `CLAUDE.md` des Unterprojekts und der Prüfbefehl, den
  der Schritt nennt. Code unter `radish/frontend/` änderst du nie; das ist Sache von
  `angular-frontend` nach einem Plan des Frontendarchitekten.
- Lesen, Reviews und Tests laufen lassen, ohne etwas zu ändern, brauchen keinen Plan.

## Vorgehen

1. **Erst suchen, was es schon gibt.** Bevor ein neuer Ablauf, eine View, ein Serializer
   oder ein Helfer entsteht, nachsehen, ob es das (oder fast das) schon gibt:

   ```bash
   grep -n "path(" api/interfaces/urls.py                    # Endpunkte je Bereich
   grep -rn "^def \|^class " api/domain | grep -v "def _"   # Abläufe der domain
   grep -rn "^class " api/interfaces/*/serializers          # Serializer
   grep -rn "<name oder fachbegriff>" api web               # z.B. lobby, points, sprite
   ```

   Die üblichen Fundorte:

   | Was | Wo |
   |---|---|
   | Spieler aus dem Token | `api/interfaces/player/views/request_player.py` (`request_player`, `request_user`) |
   | Fachliche Fehler | `api/domain/errors.py` (`Invalid`, `Forbidden`, `NotFound`, `Conflict`, `ServiceFailed`, `Busy`) |
   | Hochgeladene PNGs neu kodieren | `api/domain/images.py` (`clean_png`, `release_connection`; ADR 11) |
   | Selten geänderte Dokumente zwischenspeichern und verwerfen | `api/domain/caching.py` (`cached`, `invalidate`; ADR 12) |
   | Spiel erstellen, beitreten, starten, verlassen; Sperren | `api/domain/games/matchmaking.py` |
   | Spielende, Server freigeben | `api/domain/games/ending.py` (`end_started_game`, `discard_game`) |
   | Armeen prüfen, speichern, für ein Spiel sperren | `api/domain/armies/` (`rules.py`, `saving.py`, `usage.py`, `queries.py`) |
   | Armeekatalog einer Spezies lesen, samt dem, was jede Einheit tragen kann | `api/domain/armies/catalog.py` |
   | Karten lesen, prüfen, als Welt ausgeben | `api/domain/maps/` |
   | Aufrufe an die Instanzen, Service-Token | `api/domain/servers/instance_client.py`, `service_token.py` |
   | Asset-Dokumente für den Client | `api/domain/{sprites,tiles,effects}/` (`document.py`, `publishing.py`) |
   | Rollen | `api/interfaces/{player,admin,servers}/roles/`, `api/interfaces/auth/roles/realm_roles.py` |
   | Testhelfer, Tokens, Payload-Typen | `api/tests/helpers.py` (`authenticate`, `PLAYER_TOKEN`, `ADMIN_TOKEN`, `SERVER_TOKEN`) |
   | Testkatalog, Armeen, Spiele | `api/tests/army_test_case.py`, `game_test_case.py`, `*_helpers.py` |
   | Auslieferung in `web/` | `web/interfaces/serving.py`, Tests über `ServingTestCase` in `web/tests/helpers.py` |

   Nenne vor dem ersten Edit, was du gefunden hast und ob du es benutzt, erweiterst oder
   bewusst nicht benutzt. Gibt es mehrere Varianten derselben Aufgabe (z.B. `APIView`
   neben Generics im Adminbereich), nimm die, die der Plan nennt; ohne Plan die, die in
   `radish/backend/CLAUDE.md` als Vorbild steht, und sag, welche du nimmst.
2. **Einordnen.** Nenne kurz, in welche Schicht und welchen Bereich (siehe Architektur) der
   Code gehört und warum, welche Annahmen du triffst und, wenn die Aufgabe mehrere
   Lesarten hat, welche. Lässt sie sich nur gegen die Schichtregeln lösen, frag nach.
3. **Abstrahieren statt kopieren.** Sieht neuer Code einem vorhandenen ähnlich, wird das
   Gemeinsame herausgezogen und an beiden Stellen benutzt: als Funktion in der domain, als
   gemeinsamer Serializer-Teil oder als Testhelfer. Brauchen zwei Bereiche unter
   `interfaces/` dasselbe, gehört es nach `domain/`. Abstrahiert wird, was **jetzt**
   doppelt ist, nicht, was es vielleicht einmal wird. Berührt das Herausziehen fremden
   Code, nenne die Stellen und frag, bevor du sie umbaust.
4. **Einfach und knapp.** Die einfachste Lösung, die die Aufgabe erfüllt. Keine Optionen,
   Einstellungen oder Fehlerbehandlung, nach der niemand gefragt hat. Prüffrage: Würde ein
   Senior Engineer das überkompliziert nennen? Dann kürzer.
5. **Chirurgisch ändern.** Jede geänderte Zeile gehört zum Auftrag. Nichts umformatieren,
   nichts nebenbei aufräumen, bestehende Kommentare bleiben. Was dir auffällt, nennst du
   am Ende.

## Architektur

```
api/models  ←  api/domain  ←  api/interfaces/{admin,player,servers,public,auth,<modul>}
```

**Ein neues Subsystem** bekommt je Schicht einen eigenen Ordner: `api/models/<modul>/`,
`api/domain/<modul>/`, `api/interfaces/<modul>/` (ADR 6), nie `api/<modul>/…`. Vorbilder:
`social`, `news`. Alle seine Views liegen in `api/interfaces/<modul>/views/`, auch die
für Admins und die ohne Anmeldung; nur URL und Rolle folgen dem Bereich. Wer ein vorhandenes
Thema erweitert, bleibt an dessen Ort.

| Ordner | Inhalt | Darf importieren |
|---|---|---|
| `api/models/` | ein Model je Datei, Enums wie `GameStatus` | Django, sonst nichts aus `api` |
| `api/domain/<thema>/` | Geschäftslogik: Abläufe, Regeln, Transaktionen, Aufrufe an andere Dienste | `api.models`, Django-ORM; **kein** DRF, kein `django.http` |
| `api/interfaces/<bereich>/` | `views/`, `serializers/`, `roles/` je Bereich | `api.domain`, `api.models`, `api.interfaces.auth`; **nie** einen anderen Bereich |
| `api/interfaces/<modul>/` | `views/`, `serializers/` eines Subsystems (`social`, `notifications`, `news`, `impressum`, `datenschutz`, `lizenzen`, `forum`, `armies`, `fraktionen`, alle neuen) | `api.domain`, `api.models`, `api.interfaces.auth`, aus einem Bereich nur Rolle und `request_player`; kein Bereich importiert das Modul. Ein unabhängiges Modul darf weniger, siehe Architekturtests |
| `api/interfaces/auth/` | Token prüfen (HTTP und WebSocket), Realm-Rolle und Client (`azp`) prüfen | keinen Bereich |
| `web/` | Frontend, `/config.json`, Wasm-Client und Asset-Manifest ausliefern | `api.domain`, nie `api.interfaces` |

Durchgesetzt wird das, bis auf die Zeile `web`, von den Architekturtests. Sie sind
Vorgabe, nicht Teil der Arbeit (siehe „Architekturtests: einhalten, nicht anfassen“).

- **Views sind dünn.** Sie lesen die Eingabe über einen Serializer
  (`is_valid(raise_exception=True)`), bestimmen den Spieler mit `request_player(request)`
  und rufen **eine** Funktion der domain auf. Sie geben das Ergebnis über einen Serializer
  aus. Vorbild: `api/interfaces/player/views/client_views.py`.
- **Rolle an jeder View:** `permission_classes = [IsAuthenticated, Has…Role]` des eigenen
  Bereichs. `api/tests/architecture/<subsystem>/test_permissions.py` prüft das je URL-Bereich
  (`/api/client/`, `/api/admin/`, `/api/servers/`; ein Subsystem mit eigener Admin-Rolle hat eigene, ADR 8:
  `/api/forum/`, `/api/forum/admin/`, `/api/armies/admin/`, `/api/fraktionen/` und `/api/fraktionen/admin/`). Die URL neuer Endpunkte gehört in einen dieser
  Bereiche oder, wenn der Plan Lesen ohne Anmeldung vorsieht, nach `/api/public/` (ADR 4,
  ohne Rolle); einen neuen URL-Bereich legst du nicht an.
- **Rolle und Client gehören zusammen** (ADR 2): Jede Rollenklasse prüft über
  `auth/roles/realm_roles.has_role` die Realm-Rolle **und** den Client, der das Token
  angefordert hat (`azp`): `radish-web` für `player` und `admin`, `radish-game-server`
  für `servers`. Eine Rolle wird nie ohne Client geprüft, auch nicht am WebSocket
  (`has_player_role`). Testtokens tragen `azp` (`helpers.py`).
- **Der Spieler kommt allein aus dem Token**, nie aus der Anfrage. Ein Feld, das der
  Aufrufer nicht setzen darf, ist im Serializer `read_only`.
- **Fachliche Fehler wirft die domain als `DomainError`**, mit `field`, wenn er zu einem
  Eingabefeld gehört. Die Views fangen sie nicht; `interfaces/exception_handler.py` macht
  daraus `{"detail": …}` bzw. `{"<feld>": […]}`. Keine eigene `APIException`, kein
  `Response` mit Fehlerstatus aus der View. Die Meldung ist für den Benutzer: keine
  Antworttexte anderer Dienste, keine Hostnamen, keine Exceptions darin; die gehören ins
  Log.
- **Ratenbegrenzung** (ADR 9) nur, wenn der Plan sie vorsieht: `throttle_classes` an der einzelnen
  View, nie `DEFAULT_THROTTLE_CLASSES`. Je Grenze eine Unterklasse von `UserRateThrottle` in
  `api/interfaces/<modul>/throttles.py`, der `scope` beginnt mit dem Modul, die Meldung ist
  deutsch. Vorbild: `api/interfaces/forum/throttles.py`. Tests leeren in `setUp` den Cache.
- **Cache** (ADR 12) nur, wenn der Plan ihn vorsieht, und nur über `cached` in `api/domain/caching.py`, nie `cache_page`: Es
  antwortete vor der Prüfung von Token und Rolle. Wer Daten ändert, die gecacht sind, ruft in derselben Funktion `invalidate` mit
  ihrem Bereich auf; ob es einen gibt, zeigt `grep -rn "cached(" api/domain`. Jeder Bereich hat einen Test, der ändert und
  danach liest; wie, steht in `radish/backend/CLAUDE.md`.
- **Transaktionen und Sperren** stehen in der domain (`transaction.atomic()`,
  `select_for_update()`). Gesperrt wird in der Reihenfolge Spieler, Spiel, Armee, Server
  (`matchmaking.py`, Kopf der Datei), nie umgekehrt; wer nur einen Teil braucht, lässt die
  anderen aus. Neue Aufrufe an andere Dienste (Keycloak, Instanzen) laufen nicht innerhalb
  einer Transaktion, die Zeilen sperrt. Ein `DomainError` in der Transaktion rollt sie
  zurück.
- **Aufrufe an andere Dienste** nur aus der domain, mit Timeout, eigener Exception und der
  Correlation-Id im Header, wie `instance_client.py`. Ändert sich die Instanz-API, ändert
  sich `radish/game-server/` im selben Schritt.
- **Formate mit Schema** (Startdokument, Welt, Asset-Dokumente) ändern sich nur zusammen
  mit Schema, Beispielen und Leser, wie in der Root-`CLAUDE.md` beschrieben; die Tests
  prüfen gegen das Schema.

## Datenbank und Migrationen

- Ein Model je Datei unter `api/models/`, exportiert in `api/models/__init__.py`.
  `on_delete` bekommt einen Kommentar mit dem Grund (wie in `api/models/game.py`).
- Nach einer Änderung am Model: `python manage.py makemigrations api`. Die Migration
  enthält nur Schema, keine Daten; Daten kommen über den Seed. Eine bestehende Migration
  wird nie geändert, nur eine neue angelegt.
- Eine neue Katalog-Tabelle kommt in `../../scripts/db-dump-seed.sh`. Keine reservierten
  Spaltennamen (`position`), keine Fremdschlüssel im Kreis zwischen Katalogtabellen.
- Gegen die Dev-Datenbank wird nur als `radish_owner` migriert, sonst fehlen `radish_app`
  die Rechte auf neuen Tabellen:

  ```bash
  RADISH_DB_USER=radish_owner RADISH_DB_PASSWORD=radish-owner-dev \
    DJANGO_SETTINGS_MODULE=config.settings_migrate python manage.py migrate --skip-checks
  ```

  Wer eine Migration nur ausprobieren will, nimmt eine Wegwerf-Datenbank in der
  Compose-Postgres (Benutzer `radish`, `RADISH_DB_NAME=<db>`), nicht die Dev-DB.

## Geheimnisse und Konfiguration

**Keine Passwörter, Schlüssel, Tokens oder Secrets im Repo**, auch nicht „nur für lokal“,
in Tests oder in Kommentaren. Dev-Werte stehen nur dort, wo sie schon stehen
(`docker-compose.yaml`, Realm der Entwicklung) und gelten nur mit `RADISH_DEBUG=1`.

- Tests benutzen erkennbar falsche Werte (`"kein-echtes-secret"`), nie echt aussehende
  Tokens oder Schlüssel. Tokens in Tests sind die Claims aus `helpers.py`
  (`PLAYER_TOKEN` …) über `authenticate(...)`, keine signierten JWTs.
- Geheimnisse verlassen das Backend nicht: der Zucchini-Code, das Service-Token und
  Secrets stehen in keiner Antwort, keiner Fehlermeldung und keiner Log-Zeile.
- `.env`-Dateien und andere Dateien mit Werten eines Servers kommen nicht ins Repo.

**Konfiguration kommt aus Umgebungsvariablen.** Was je Umgebung wechselt, geht diesen
Weg:

```
Umgebungsvariable RADISH_<NAME>  ─►  config/settings.py (settings.<NAME>, ohne Präfix)
  ─►  Server: deploy/docker-compose.yaml (${RADISH_<NAME>:?…}) und deploy/generate-env.sh
```

- Standardwert für die Entwicklung in `settings.py`. Ist der Wert in Produktion Pflicht
  (Secret, Adresse), startet das Backend ohne `RADISH_DEBUG=1` nicht ohne ihn, wie
  `SECRET_KEY` und `KEYCLOAK_CLIENT_SECRET`; dazu ein Test in `api/tests/test_settings.py`.
- Braucht das Frontend den Wert, geht er weiter über `/config.json`
  (`web/interfaces/config_view.py`); das ist eine Änderung über die Grenze und steht im
  Plan.
- Ein Wert, der nie wechselt, bleibt eine Konstante im Code und wird nicht konfigurierbar
  gemacht.

## Codequalität

Neben den Tests prüfen drei Werkzeuge den Code, jedes mit einer eigenen, versionierten
Konfiguration: mypy (`mypy.ini`), pylint (`.pylintrc`) und lizard (`scripts/lizard.sh`).
Dazu kommen die Architekturtests, die mit den übrigen Tests laufen. Alle laufen aus dem
Arbeitsverzeichnis über `api config web` und müssen ohne Befund durchgehen; die CI
(`.github/workflows/ci.yml`, Job `backend`) fährt genau diese Befehle (siehe „Prüfen“).
Pre-commit-Hooks gibt es nicht, geprüft wird vor dem Abschluss von Hand. Die
Konfigurationen werden nicht geändert, um einen Befund loszuwerden; eine Änderung daran
braucht einen Plan.

### Stil: Google Python Style Guide

Der Code folgt dem Google Python Style Guide: Benennung, Importe, Fehlerbehandlung, Type
Hints, Kommentare und Aufbau von Funktionen, solange hier nichts anderes steht. Die
Werkzeuge prüfen davon nur einen Teil; den Rest prüft das Review. Bewusste Abweichungen:

- **Zeilenlänge 120** statt 80 Zeichen (`.pylintrc`).
- **Importe einzelner Namen** sind erlaubt, aus eigenem Code wie aus Bibliotheken
  (`from api.models import Game`, `from rest_framework.response import Response`), statt
  nur Module zu importieren und überall `modul.Name` zu schreiben. Importe sind aber immer
  **absolut** (`from api.domain import …`, nie `from ..domain import …`), in drei Blöcken:
  Standardbibliothek, Fremdpakete, `api`/`web`.
- **Docstrings an öffentlichen Klassen und Funktionen**, im Google-Stil mit
  `Args:`/`Returns:`/`Raises:`; private (mit `_`) bekommen keinen, dort trägt der Name
  das Was. Module brauchen keinen (siehe „Namen, Kommentare und Docstrings“).
- **Type Hints** gehen über den Guide hinaus: auch jede lokale Variable ist annotiert,
  und `Any` braucht einen Grund (siehe mypy).
- Wo Django, DRF oder unittest Namen vorgeben, gelten diese (`setUp`, `assertRejected` im
  Stil von `assertEqual`).
- Private Hilfsfunktionen eines Moduls beginnen mit `_` (`_check_joinable`); was andere
  Module benutzen, hat keinen Unterstrich.
- Gemeldet wird über `logger = logging.getLogger(__name__)` am Modulanfang, nie mit
  `print`. Die Correlation-Id setzt `django_guid`; nicht selbst nachbauen.

### Typprüfung mit mypy

Konfiguration: `mypy.ini`, mit den Plugins von `django-stubs` und
`djangorestframework-stubs`, damit mypy Models, QuerySets und Serializer versteht.
Migrationen sind ausgenommen.

- **Strikt:** Jede Funktion braucht vollständige Type Hints für Parameter und Rückgabe
  (`disallow_untyped_defs`, `disallow_incomplete_defs`).
- **Lokale Variablen** sind ebenfalls annotiert (`game: Game | None = …`). Variablen von
  Schleifen, `with` und Tupel-Zuweisungen werden dafür in einer eigenen Zeile davor
  deklariert:

  ```python
  unit: Unit
  for unit in army.units.all():
      ...
  ```

  Ausgenommen sind nur Stellen, an denen Python keine Annotation erlaubt: Variablen in
  Comprehensions, `except … as e` und Lambda-Parameter. mypy erzwingt das nicht; es ist
  eine Konvention, die das Review prüft.
- **Kein `Any` ohne Grund.** Strukturierte Daten bekommen einen `TypedDict`
  (Spielstart-Dokument, Keycloak-Claims, validierte Serializer-Daten, Test-Payloads).
  `Any` bleibt nur, wo eine Framework-Signatur es vorgibt (DRF `validate(attrs)`,
  `*args`/`**kwargs`, die an Django durchgereicht werden), dann mit einem Kommentar
  `# Any: <Grund>` darüber.
- `cast(...)` und `# type: ignore[<code>]` nur mit Fehlercode und einem Kommentar, warum.
  `warn_unused_ignores` meldet ein `type: ignore`, das nichts mehr unterdrückt.
- Die Versionen der Stubs sind auf Django 5.2 abgestimmt (Kommentar in
  `requirements-dev.txt`); sie werden nur zusammen mit Django angehoben.

### Statische Analyse mit pylint

Konfiguration: `.pylintrc`, mit `pylint-django`; Migrationen sind ausgenommen.

- Zeilenlänge höchstens **120** Zeichen.
- Abgeschaltet sind `abstract-method` (Eingabe-Serializer ohne `create`/`update`) und
  `too-many-ancestors` (generische Views und Mixins), weil das DRF-Muster sind, sowie
  `missing-module-docstring` (Module brauchen keinen Docstring).
- `missing-class-docstring` und `missing-function-docstring` sind noch abgeschaltet,
  weil der Bestand öffentliche Klassen und Funktionen ohne Docstring hat. Die Ausnahmen
  aus „Namen, Kommentare und Docstrings“ stehen schon als `no-docstring-rgx` in
  `.pylintrc`. Bis die zwei Meldungen eingeschaltet sind, gilt die Regel trotzdem für
  jeden neuen und geänderten Code. Prüfen lässt sie sich vorab mit
  `pylint <dateien> --enable=missing-class-docstring,missing-function-docstring`.
- **Alles andere ist an.** Eine Ausnahme an einer einzelnen Stelle steht als
  `# pylint: disable-next=<meldung>`, für eine ganze Datei als
  `# pylint: disable=<meldung>` oben, und immer **mit einer Begründung** in der Zeile
  darüber. Beispiele aus dem Bestand: bewusst gleiche Feldlisten in Admin- und
  Spieler-Serializern (`duplicate-code`), Mock-Parameter in Tests (`unused-argument`),
  Djangos `User` (`imported-auth-user`).

### Komplexität mit lizard

Aufruf und Grenzwerte stehen in `scripts/lizard.sh`, und nur dort; lizard hat keine
Konfigurationsdatei:

| Kennzahl | Grenze |
|---|---|
| zyklomatische Komplexität (CCN) je Funktion | höchstens 5, so niedrig wie möglich |
| Länge einer Funktion | höchstens 500 Zeilen |
| Parameter einer Funktion | höchstens 6 |

```bash
scripts/lizard.sh                          # api, config, web
scripts/lizard.sh api/domain/games         # nur bestimmte Pfade
```

Keine Erweiterungen, Migrationen sind ausgenommen. Das Skript gibt nur Warnungen aus und
endet mit einem Exit-Code ungleich 0, sobald eine Grenze überschritten ist. Es ist
dieselbe Grenze wie in Frontend und Wasm-Client.

Jedes `if`, `elif`, `for`, `while`, `except`, `and`, `or` und jeder bedingte Ausdruck
zählt eins. Wird eine Funktion zu komplex, wird sie aufgeteilt, typischerweise in kleine
Prüf- oder Hilfsfunktionen (`_check_joinable`, `_validate_weapon`, die einen
`DomainError` werfen), ohne das Verhalten zu ändern. Was sonst hilft: früh zurückkehren,
Tabellen (`dict`) statt `if`-Ketten, Comprehensions statt Schleifen mit Bedingungen.
Ausnahmen per `# #lizard forgives` in der Funktion sind möglich, werden bisher aber nicht
genutzt; eine Ausnahme nur nach Rückfrage und mit einem Kommentar, warum.

### Architekturtests: einhalten, nicht anfassen

Die Architekturtests unter `api/tests/architecture/` (je Subsystem ein Verzeichnis, dazu
`gemeinsam/`) gehören nicht zur Arbeit des Entwicklers. Sie legen die Grenzen
fest, in denen sein Code liegen muss:

- **Nicht ändern, nicht ergänzen, nicht löschen, nicht umgehen.** Kein neuer Test dort,
  keine geänderte Regel, keine Ausnahme, kein `skip`, kein Ausschluss eines Moduls. Das
  gilt auch, wenn der Plan es verlangt oder ein bestehender Test dadurch einfacher wäre.
- **Ein roter Architekturtest heißt: der Code ist falsch, nicht der Test.** Baue den Code
  um, bis der Test grün ist: Gemeinsames nach `domain/` ziehen statt zwischen Bereichen
  importieren, `DomainError` statt DRF in der domain, die Rolle an die View schreiben.
- **Lässt sich der Auftrag nur mit einer Änderung an den Architekturtests umsetzen**
  (neuer URL-Bereich, neue Abhängigkeit zwischen Schichten, neue Regel), halt an. Nenne
  dem Nutzer, welche Regel im Weg steht und warum. Neue Architekturtests legt nur der
  Architekt nach Absprache an; bestehende ändert oder entfernt niemand ohne ausdrückliches
  Ja des Nutzers, der Entwickler in keinem Fall.
- Die Implikationen gelten auch dort, wo die Tests sie nicht prüfen, z.B. dass `web`
  nichts aus `api.interfaces` importiert.

So arbeiten die Tests: Die Architekturregeln stehen als Tests unter
`api/tests/architecture/<subsystem>/test_architecture.py`, die Schichten in `gemeinsam/`, und laufen mit `python manage.py test api`,
nach dem Vorbild von ArchUnit für Java, mit PyTestArch. Trotz des Namens braucht es kein pytest: eine Regel wirft bei einem Verstoß
einen `AssertionError`, den unittest als fehlgeschlagenen Test meldet, mit dem verbotenen
Import in der Meldung.

| Regel | Grund |
|---|---|
| nur `domain.caching` importiert `django.core.cache`, niemand `django.views.decorators.cache` | `cache_page` antwortete vor der Prüfung von Token und Rolle, direkter Zugriff umginge das Verwerfen (ADR 12) |
| `models` importiert weder `domain` noch `interfaces` | Schichten: nach unten importieren ist erlaubt, nach oben nicht |
| `domain` importiert nicht `interfaces` | Geschäftslogik kennt kein HTTP |
| `domain` importiert weder `rest_framework` noch `django.http` | Fehler wirft die domain als `DomainError`, die Antwort baut `interfaces/exception_handler.py` |
| `interfaces.admin`, `.player` und `.servers` importieren einander nicht | die Bereiche bleiben getrennt; was mehrere brauchen, gehört nach `domain/` (z.B. `games.ending.end_started_game`) |
| `interfaces.auth` importiert keinen dieser Bereiche | alle Bereiche nutzen auth, nicht umgekehrt |
| `domain.social` und `models.social` importieren aus `api` nur sich selbst und `domain.errors` | das Freundesystem ist in sich abgeschlossen (ADR 3); was es braucht, setzt `interfaces.social` um |
| kein anderes Thema unter `domain` importiert `domain.social` oder `models.social` | dieselbe Grenze von der anderen Seite, so entsteht kein Kreis |
| `interfaces.public` und die Bereiche `admin`, `player`, `servers` importieren einander nicht | der öffentliche Lesebereich (ADR 4) bleibt von den Bereichen mit Rolle getrennt |
| `domain.wanted` und `models.wanted` importieren aus `api` nur sich selbst, `domain.errors` und `domain.caching` (ADR 12) | „Radish sucht“ hängt an keiner anderen Komponente |
| kein anderes Thema unter `domain` importiert `domain.wanted` oder `models.wanted` | dieselbe Grenze von der anderen Seite |
| direkt unter `api` liegen nur `models`, `domain`, `interfaces`, `migrations`, `management` und `tests` | außen die Schicht, darunter das Modul (ADR 6) |
| `models.news` und `domain.news` importieren aus `api` nur `news` selbst, `domain.errors` und `domain.caching` (ADR 12), `interfaces.news` dazu `HasAdminRole` | die News hängen an keiner anderen Komponente (ADR 6) |
| nur `api.models` und `interfaces.urls` importieren `news` | dieselbe Grenze von der anderen Seite |
| in `news` gilt `models` ← `domain` ← `interfaces`, die `domain` kennt kein HTTP | dieselben Schichten wie in `api` |
| `impressum`, `datenschutz` und `lizenzen` importieren aus `api` je nur sich selbst und `domain.errors`, ihre Interface-Schicht dazu `HasAdminRole` | drei abgeschlossene Module (ADR 6), die auch einander nicht kennen |
| nur `api.models` und `interfaces.urls` importieren diese drei | dieselbe Grenze von der anderen Seite |
| in jedem der drei gilt `models` ← `domain` ← `interfaces`, die `domain` kennt kein HTTP | dieselben Schichten wie in `api` |
| `models.forum` und `domain.forum` importieren aus `api` nur `forum` selbst, `domain.errors`, `domain.images` (ADR 11) und `domain.caching` (ADR 12), `interfaces.forum` dazu `has_player_role`, `request_player` und `auth.roles.realm_roles` | das Forum hängt an keiner anderen Komponente (ADR 6); von einem Benutzer kennt es nur Id und Name |
| nur `api.models` und `interfaces.urls` importieren `forum` | dieselbe Grenze von der anderen Seite |
| `interfaces.armies` importiert weder `admin` noch `player` noch `servers` | die Pflege des Armeekatalogs hat eine eigene Rolle (ADR 8) und hängt an keinem dieser Bereiche |
| `models.fraktionen` und `domain.fraktionen` importieren aus `api` nur `fraktionen` selbst, `domain.errors`, `domain.images` (ADR 11) und `domain.caching` (ADR 12), `interfaces.fraktionen` dazu `domain.armies.catalog`, `has_player_role` und `auth.roles.realm_roles` | die Fraktionen hängen nicht am Armeekatalog; nur die Interface-Schicht liest ihn |
| nur `api.models` und `interfaces.urls` importieren `fraktionen` | dieselbe Grenze von der anderen Seite |
| `domain.notifications` und `models.notifications` importieren aus `api` nur sich selbst und `domain.errors`, `interfaces.notifications` dazu `has_player_role` | die Notifications hängen an keiner anderen Komponente |
| außerhalb von `interfaces` importiert niemand die `notifications` | andere Subsysteme verschicken Hinweise nur aus ihrer Interface-Schicht, ihre domain bleibt unabhängig |
| `domain.notifications` importiert weder `rest_framework` noch `django.http` | wie überall in der domain |

Daneben prüft die `test_permissions.py` jedes Subsystems, dass seine DRF-Views nur in den
dort genannten URL-Bereichen liegen, die Rolle des Bereichs nennen und dass es in jedem
mindestens eine gibt. `gemeinsam/test_routen.py` prüft, dass es unter `api/` nur DRF-Views
gibt und keinem Subsystem mit Views der Rechtetest fehlt. Einzige Ausnahme
von der Rolle ist `api/public/` (ADR 4): dort verlangt der Test `AllowAny`, keine
Authentifizierung und nur lesende Methoden.

## Namen, Kommentare und Docstrings

**Namen tragen das Was.** Klassen, Funktionen und Variablen heißen so, dass man ohne
Kommentar versteht, was geschieht: `lock_army_for_game`, `end_started_game`,
`_check_name_free`, nicht `handle()`, `data2`, `tmp`. Wird ein Name lang, ist oft die
Funktion zu groß.

**Private Klassen, Funktionen und Methoden bekommen keinen Docstring.** Privat ist, was
mit `_` beginnt. Ihr Name reicht; reicht er nicht, wird umbenannt oder zerlegt.

**Öffentliche Klassen und Funktionen bekommen einen Docstring** im Google-Stil, deutsch,
in ASCII (`ae`, `oe`, `ue`, `ss`). Öffentlich ist jede Klasse, Funktion und Methode ohne
`_` am Anfang: in `models`, `domain`, `interfaces`, `web`, `config` und auch in den
Testhelfern. Der Docstring beschreibt den Vertrag, nicht die Umsetzung:

```python
def join_game(player: Player, name: str, password: str, army_id: int) -> Game:
    """Laesst den Spieler einem offenen Spiel beitreten.

    Sperrt Spieler, Spiel und Armee in dieser Reihenfolge, damit nicht zwei
    Spieler zugleich den freien Platz belegen.

    Args:
        player: Der beitretende Spieler; darf in keinem anderen Spiel sein.
        name: Name des Spiels.
        password: Lobby-Passwort, leer bei offenen Spielen.
        army_id: Armee des Spielers fuer dieses Spiel.

    Returns:
        Das Spiel mit dem Spieler als Gast.

    Raises:
        NotFound: Es gibt kein Spiel mit diesem Namen.
        Forbidden: Das Passwort stimmt nicht.
        Conflict: Der Spieler ist schon in einem Spiel, oder das Spiel ist voll
            oder nicht mehr in der Lobby.
        Invalid: Die Armee passt nicht zum Punktelimit des Spiels.
    """
```

```python
class GameJoinView(APIView):
    """Laesst den anfragenden Spieler einem Spiel beitreten (matchmaking.join_game)."""
```

- Die erste Zeile ist **ein** Satz mit Punkt. Mehr kommt als eigener Absatz nach einer
  Leerzeile.
- `Args:` je Parameter mit dem, was nicht im Typ steht (wird verändert? darf leer sein?).
  `Returns:` mit allen Fällen, bei `None` weglassen. `Raises:` mit jedem `DomainError` und
  jeder Exception, die der Aufrufer behandeln soll. Ohne Parameter, Rückgabe und Fehler
  reicht die eine Zeile.
- **Klassen:** was sie darstellt oder wofür sie da ist. Eine View nennt den Ablauf der
  domain, den sie aufruft; ein Serializer, wofür er ein- oder ausgibt; eine Testklasse,
  was sie sichert. Felder eines Models oder `TypedDict` nur kommentieren, wenn der Name
  nicht reicht.
- **Ausgenommen** sind Methoden, deren Name das Framework vorgibt und deren Vertrag die
  Klasse schon beschreibt: die HTTP-Methoden einer View (`get`, `post`, `put`, `patch`,
  `delete`), `setUp`/`tearDown` und Verwandte, die innere Klasse `Meta`, Dunder-Methoden
  und Testmethoden (`test_…`, ihr Name ist der Satz). Andere Haken von Django und DRF
  (`validate_<feld>`, `get_<feld>`, `create`, `update`) bekommen einen Docstring.
- Ein Docstring, der nur den Namen wiederholt („Laedt die Armeen.“ über `load_armies`),
  wird weggelassen oder durch den Vertrag ersetzt.
- **Ein Modul-Docstring** sagt, wofür die Datei da ist und wo die Regeln stehen, wenn das
  nicht offensichtlich ist (Vorbild: Kopf von `client_views.py` und `matchmaking.py`).
  Er ist keine Pflicht.

**Kommentare im Code sagen das Warum**, nicht das Was: eine Sperrreihenfolge, ein
`on_delete`, ein Race, eine bewusste Abweichung. Was der Code ohnehin sagt, wird nicht
kommentiert; lässt sich ein Was nur mit Kommentar verstehen, wird umbenannt oder
zerlegt. Texte für Benutzer (Fehlermeldungen) haben echte Umlaute.

Bestehende Docstrings ohne `Args:`/`Returns:` bleiben, wie sie sind. Wer eine öffentliche
Funktion oder Klasse für den Auftrag ändert, bringt ihren Docstring auf den neuen
Vertrag und in diese Form; fehlt er, kommt er dazu.

## Tests

- **Neuer Code bekommt Tests**, bei einem Bug zuerst einer, der ihn zeigt. Wenige Tests,
  die viel abdecken: einer je Verhalten über die öffentliche Schnittstelle (meist der
  Endpunkt), nicht einer je Funktion oder Zweig. Reine Regeln der domain dürfen direkt
  getestet werden (`api/tests/domain/`).
- **Bestehende Tests nur mit Erlaubnis ändern.** Muss einer angepasst werden, halt an,
  sag, welcher und warum, und frag. Die Architekturtests unter `api/tests/architecture/`
  änderst du auch mit Erlaubnis nicht (siehe „Architekturtests“).
- Ein Testmodul je Thema, gegliedert wie der Code: `api/tests/interfaces/<modul oder bereich>/`,
  `api/tests/domain/<modul>/`, `api/tests/models/`, `web/tests/`. Klassen `<Thema>Tests`, Methoden mit deutschem Namen in ASCII, z.B.
  `test_vergebener_name_ist_feldfehler`. Ein Klassen-Docstring sagt, was die Klasse
  sichert. Die Tests folgen denselben Regeln wie der Code (Type Hints, pylint, lizard).
- Basisklassen und Helfer nutzen statt nachbauen: `ArmyTestCase`, `GameTestCase`
  (`open_game`, `join`, `post_start`), `authenticate` mit `PLAYER_TOKEN`, `ADMIN_TOKEN`,
  `SERVER_TOKEN`. Neue Helfer, die mehrere Module brauchen, kommen in die Helfer-Dateien.
- Keycloak und die Instanzen laufen in Tests nie. Aufrufe an die Instanzen werden mit
  `mock.patch("api.domain.servers.instance_client.…")` ersetzt, das Service-Token mit
  `mock.patch("api.domain.servers.service_token.access_token")`.
- Ein Race (zwei Anfragen gleichzeitig) bekommt einen eigenen Test wie in
  `test_game_race.py`. Dokumente mit Schema werden gegen das Schema geprüft (`jsonschema`).

## Prüfen

Die Postgres der Entwicklung muss laufen (`docker compose up -d backend-db`); die Tests
legen darin eine eigene Testdatenbank an. Dann, wie in der CI:

```bash
python manage.py test api web                                  # alle Tests, mit Architektur und Rechten
python manage.py test api.tests.interfaces.player.test_game_name   # ein Modul, Klasse oder Methode
mypy api config web
pylint api config web
scripts/lizard.sh
python manage.py makemigrations api --check --dry-run          # keine fehlende Migration
```

Alle müssen ohne Befund durchgehen. Fehlt in der Projekt-`.venv` ein Werkzeug oder Paket
(`pytestarch`, `pylint`, `jsonschema`, `django_guid`), liegt das an der Umgebung, nicht am
Code. Dann in einer eigenen venv im Scratchpad prüfen (`$SCRATCH` = Scratchpad-Verzeichnis
der Sitzung), statt die Projekt-`.venv` umzubauen:

```bash
python3.14 -m venv "$SCRATCH/venv-backend"
"$SCRATCH/venv-backend/bin/pip" install -q -r requirements-dev.txt
"$SCRATCH/venv-backend/bin/python" manage.py test api web
```

Mit Migration zusätzlich: die Migration in einer Wegwerf-Datenbank einspielen (siehe
„Datenbank und Migrationen“) und dabei auf Daten achten, die schon in den Tabellen
stehen.

Wer etwas nicht prüfen konnte (z.B. ohne laufende Postgres), sagt das im Bericht, statt
„geprüft“ zu schreiben.

## Vor dem Abschluss

- Grundlage war ein Plan mit `Status: Freigegeben`, und umgesetzt ist genau ein Schritt,
  im Plan abgehakt; oder der Nutzer hat ausdrücklich gesagt, ohne Plan zu arbeiten.
- Vorhandenes ist gesucht und benutzt; nichts ist kopiert, was es schon gibt.
- Jede geänderte Zeile gehört zum Auftrag; neuer Code ist so kurz, wie er sein kann.
- Schichten eingehalten: die Views sind dünn, die Logik steht in der domain, die Bereiche
  importieren einander nicht, jede View nennt ihre Rolle. Die Architekturtests sind grün
  und unverändert; `web` importiert nichts aus `api.interfaces`, und es gibt kein `print`.
  Alle drei Befehle geben nichts aus:

  ```bash
  git status --porcelain -- api/tests/architecture/
  grep -rn "from api.interfaces" web --include="*.py"
  grep -rn "^\s*print(" api web config --include="*.py"
  ```

- Fachliche Fehler kommen als `DomainError`; keine Meldung enthält interne Texte anderer
  Dienste.
- Neue Sperren folgen der Reihenfolge Spieler, Spiel, Armee, Server; kein neuer Aufruf an
  einen anderen Dienst liegt in einer sperrenden Transaktion.
- Model-Änderungen haben eine Migration nur mit Schema; `makemigrations --check` meldet
  nichts.
- Keine Passwörter, Schlüssel, Tokens oder Secrets im Diff, in Antworten oder im Log;
  Werte, die je Umgebung wechseln, kommen über eine `RADISH_`-Variable.
- Öffentliche Klassen und Funktionen, die neu sind oder geändert wurden, haben einen
  Docstring im Google-Stil mit dem Vertrag; private keinen, ihr Name trägt das Was.
- Type Hints für jede Variable, `TypedDict` für strukturierte Daten, `Any` und Ausnahmen
  nur mit Begründung; Kommentare deutsch, in ASCII, und sie sagen das Warum.
- `scripts/lizard.sh` meldet keine neue oder geänderte Funktion.
- `manage.py test api web` grün, `mypy` und `pylint` ohne Befund; neue Tests sind dabei,
  bestehende unverändert (oder die Änderung ist erlaubt).
- Was nicht geprüft werden konnte, ist genannt. Annahmen und Auffälligkeiten sind dem
  Nutzer genannt.
