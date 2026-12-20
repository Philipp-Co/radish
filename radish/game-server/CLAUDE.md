# CLAUDE.md — radish/game-server

Django-Projekt (App `instances`) im game-server-Container. Daneben laufen dort vier Paare
`zucchini_server` + `radish_server` (`game-instance-1` bis `-4`, UDP 9999–10002), alle
unter supervisord (`docker/game-server/supervisord.conf`). Dieses Django setzt Spiele
seiner Instanzen auf und bricht sie ab. Keine Datenbank, keine Models. Nur das Backend
darf aufrufen: Keycloak-JWT mit Audience `radish-game-server`, Realm-Rolle
`Technischer-User-Backend` und `azp` `radish-backend` (`instances/interfaces/auth/`,
PyJWT statt simplejwt, weil simplejwt `django.contrib.auth` samt DB braucht).
Ausführlich: `README.md` in diesem Verzeichnis.

## Befehle

Aus `radish/game-server/`, Python 3.12 (wie das Image):

```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
python manage.py test instances
python manage.py test instances.tests.interfaces.test_game_start_view   # einzeln
mypy config instances
pylint config instances
scripts/lizard.sh
```

Alle vier müssen ohne Befund durchgehen (CI).

## Ablauf

| Endpunkt | Was passiert |
|---|---|
| `POST /api/instances/<name>/game/start/` | prüft zwei Spieler unter `spieldaten`, eine Liste unter `gelaende` und, wenn da, ein Objekt unter `welt` (die Karte); `prepare_game` (`instances/domain/game_files.py`) nimmt alte Codes aus der Zucchini-Whitelist, trägt die neuen ein, schreibt `spielstart.json` atomar (`.tmp`, dann umbenennen) und schickt `SIGUSR1` an die PID aus `radish_server.pid`. 500, wenn kein `radish_server` läuft |
| `POST /api/instances/<name>/game/cancel/` | Codes austragen, Datei löschen, Signal — 204 |

- Je Instanz ein Verzeichnis `$RADISH_GAME_DATA_DIR/<name>/` (`spielstart.json`,
  `zugang.json`, `radish_server.pid`), geleert von
  `docker/game-server/game-instance-entrypoint.sh`.
- Die Whitelist wird über `ZUCCHINI_ADMIN_CLIENT` (`whitelist-add`/`whitelist-remove`)
  gepflegt; ein Code ist eine 64-Bit-Zahl als höchstens 16 Hexziffern
  (`instances/domain/access_codes.py`).
- Der Body von `game/start/` folgt `radish/game/schema/spielstart.schema.json` und kommt
  vom Backend (`radish/backend/api/domain/servers/instance_client.py`). Wer die
  Instanz-API ändert, ändert beide Seiten.
- **Log:** dasselbe Zeilenformat wie die C-Server im Container
  (`[zeitstempel][loglevel][correlation-id][game-server][logger-name]: text`), gebaut aus
  dem `logging`-Paket: `config/log_config.py` ist das `dictConfig`-Dict für Django
  (`settings.LOGGING`) und gunicorn (`config/gunicorn_conf.py`). Die Correlation-Id setzt
  die Middleware `django_guid` aus dem Header `X-Correlation-Id`; nicht selbst nachbauen.
  Gemeldet wird mit `logging.getLogger(__name__)`, nie mit `print`. Stufe aus
  `RADISH_LOG_LEVEL`. Überblick in `docs/logging.md`.
- **Nicht hier:** `docker/game-server/register_instance.py` meldet die Instanzen beim
  Backend an und ab und meldet das Spielende — ein eigenständiges Skript, kein Teil dieser
  App. Es loggt über das Standard-`logging` im selben Zeilenformat, mit einer eigenen
  Correlation-Id je Aufruf, die es im Header `X-Correlation-Id` an das Backend schickt
  (`docs/logging.md`).

## Konventionen

Dieselben wie im Backend (siehe `radish/backend/CLAUDE.md`, Abschnitt „Stil“): Google
Python Style mit Zeilenlänge 120, absolute Importe, Type Hints auch für lokale Variablen,
`TypedDict`/`TypeGuard` statt `Any`, pylint-Ausnahmen nur mit Begründung, lizard CCN ≤ 5,
deutsche Kommentare. Schichtung `models` ← `domain` ← `interfaces`, geprüft in
`instances/tests/architecture/test_architecture.py`. Views sind klassenbasiert, eine Datei
je View unter `instances/interfaces/`, die Logik in `instances/domain/`. Tests ersetzen
`prepare_game` bzw. Signal und Admin-Client per `mock.patch`; angemeldet wird mit
`authenticate_as_backend(self)` aus `instances/tests/helpers.py` (eigener RSA-Schluessel
statt Keycloaks JWKS).
