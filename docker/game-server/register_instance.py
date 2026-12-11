#!/usr/bin/env python3
"""
Meldet diese Game-Instanz beim Backend an- bzw. wieder ab (siehe
radish/backend/api/interfaces/servers/views/server_views.py: POST/DELETE api/servers/) und meldet
das Ende eines Spiels (POST api/servers/<name>/game-finished/).

    register_instance.py register
    register_instance.py deregister
    register_instance.py game-finished <winner> <loser>
    register_instance.py game-finished draw

Anmelden und Abmelden ruft game-instance-entrypoint.sh, einmal beim Start
("register") und einmal beim Beenden ("deregister"). Das Spielende ruft
radish_server, sobald ein Spiel vorbei ist (RADISH_GAME_FINISHED_COMMAND,
siehe radish/game-server-core/src/interface/game_report.h). Nicht von Django selbst, das
bleibt weiterhin eine leere Huelle (siehe config/settings.py). Kein Modul
unter instances/, weil dieses Skript nichts mit der Django-Anwendung
dieses Containers zu tun hat: es meldet sich beim *anderen* Backend
(radish/backend/) an, nicht bei sich selbst.

Authentifiziert sich als Service-Account per Client-Credentials-Grant gegen
Keycloak (Client "radish-game-server", siehe
docker/keycloak/realm-radish.json) -- kein Nutzer-Login, sondern ein
technischer Account mit der Realm-Rolle "Technischer-User-Server". Ein
frisches Token pro Aufruf, keine Wiederverwendung: Start und Ende dieses
Skripts koennen beliebig weit auseinander liegen, ein einmal geholtes Token
waere laengst abgelaufen.

Log: Standard-logging von Python, eine Zeile je Meldung nach stdout, im
Format der uebrigen Teile (docs/logging.md):

    [zeitstempel][loglevel][correlation-id][instanz][name]: text

Jeder Aufruf erzeugt seine eigene Correlation-Id (CORRELATION_ID) und
schickt sie im Header X-Correlation-Id an das Backend, das sie in seine
Zeilen uebernimmt (django_guid). Das Feld instanz bleibt leer ("-"). Die
Stufe kommt aus RADISH_LOG_LEVEL wie bei radish_server, das dieses Skript
startet; fehlt sie oder ist sie unbekannt, gilt INFO. Ein Fehlschlag endet
mit einer ERROR-Zeile und Exit-Code 1, nicht mit einem Traceback.
"""

import logging
import os
import sys
import time
import uuid

import requests

# Die Stufen wie in radish/logging; die Variable heisst wie bei radish_server.
LOG_LEVEL_VARIABLE = "RADISH_LOG_LEVEL"
LOG_LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR")
DEFAULT_LOG_LEVEL = "INFO"

# Je Aufruf des Skripts eine, 32 Hexziffern wie in radish/logging.
CORRELATION_ID = uuid.uuid4().hex
CORRELATION_ID_HEADER = "X-Correlation-Id"

LOG_FORMAT = f"[%(asctime)s.%(msecs)03dZ][%(levelname)-7s][{CORRELATION_ID}][-][%(name)s]: %(message)s"
LOG_DATE_FORMAT = "%Y-%m-%dT%H:%M:%S"

TIMEOUT_SECONDS = 10

logger = logging.getLogger("register_instance")


def _configure_logging() -> None:
    """Richtet das Log ein: stdout, Zeit in UTC, Stufe aus RADISH_LOG_LEVEL."""
    text: str = os.environ.get(LOG_LEVEL_VARIABLE, "").strip()
    level: str = text.upper() if text.upper() in LOG_LEVELS else DEFAULT_LOG_LEVEL
    logging.Formatter.converter = time.gmtime
    logging.basicConfig(stream=sys.stdout, level=level, format=LOG_FORMAT, datefmt=LOG_DATE_FORMAT)
    if text and text.upper() not in LOG_LEVELS:
        logger.warning("Unbekannte Stufe '%s' in %s -- es gilt %s.", text, LOG_LEVEL_VARIABLE, DEFAULT_LOG_LEVEL)


def _backend_headers(token: str) -> dict[str, str]:
    """Anmeldung und Correlation-Id fuer jeden Aufruf an das Backend."""
    return {"Authorization": f"Bearer {token}", CORRELATION_ID_HEADER: CORRELATION_ID}


def _check(response: requests.Response) -> None:
    """
    Endet mit Exit-Code 1, wenn die Antwort ein Fehler ist -- mit Status, URL
    und Antwortkoerper im Log. Ohne den Koerper stuende bei einem 401/403/400
    nur da, dass, nicht wieso (z.B. DRFs {"detail": "..."} bei einem
    abgelehnten Token). Das laeuft in docker logs/supervisord und ist der
    einzige Ort, an dem sich das noch nachvollziehen laesst.
    """
    if not response.ok:
        logger.error("%s von %s: %s", response.status_code, response.url, response.text)
        sys.exit(1)


def _env(name: str) -> str:
    value: str | None = os.environ.get(name)
    if not value:
        logger.error("%s ist nicht gesetzt.", name)
        sys.exit(1)
    return value


def _fetch_access_token() -> str:
    token_url: str = _env("RADISH_KEYCLOAK_TOKEN_URL")
    client_id: str = _env("RADISH_KEYCLOAK_CLIENT_ID")
    client_secret: str = _env("RADISH_KEYCLOAK_CLIENT_SECRET")

    response: requests.Response = requests.post(
        token_url,
        data={
            "grant_type": "client_credentials",
            "client_id": client_id,
            "client_secret": client_secret,
        },
        timeout=TIMEOUT_SECONDS,
    )
    _check(response)
    token: str = response.json()["access_token"]
    return token


def register() -> None:
    """
    Meldet die Instanz an. Ein Fehlschlag hier ist absichtlich fatal (siehe
    game-instance-entrypoint.sh, kein "|| true" beim Aufruf): eine Instanz,
    die niemand finden kann, soll nicht still weiterlaufen, sondern
    supervisord soll sie als abgestuerzt behandeln und neu versuchen --
    ausser bei 400 (Name schon vergeben), siehe unten.
    """
    name: str = _env("RADISH_GAME_SERVER_NAME")
    # Muss keine IP sein -- radish/backend/api/models/game_server.py, GameServer.address
    # ist ein CharField und nimmt z.B. auch einen Docker-Compose-
    # Servicenamen wie "game-server" an (siehe docker-compose.yaml).
    address: str = _env("RADISH_GAME_SERVER_ADDRESS")
    port: str = _env("RADISH_GAME_SERVER_PORT")
    backend_url: str = _env("RADISH_BACKEND_URL")
    # HTTP-Adresse der Instanz-API dieses Containers (radish/game-server/
    # instances/interfaces/), ueber die das Backend Spiele startet/abbricht --
    # siehe GameServer.control_url in radish/backend/api/models/game_server.py.
    control_url: str = _env("RADISH_GAME_SERVER_CONTROL_URL")
    # Name der Instanz in diesem Container (Zucchini-Name, Pfadteil der
    # Instanz-API) -- anders als "name" nur hier eindeutig, siehe
    # GameServer.instance_name. Name, Port und dieser Name kommen je Instanz
    # aus game-instance-entrypoint.sh, nicht aus docker-compose.yaml.
    instance_name: str = _env("RADISH_GAME_INSTANCE_NAME")

    token: str = _fetch_access_token()
    response: requests.Response = requests.post(
        f"{backend_url}/api/servers/",
        json={
            "name": name,
            "address": address,
            "port": int(port),
            "control_url": control_url,
            "instance_name": instance_name,
        },
        headers=_backend_headers(token),
        timeout=TIMEOUT_SECONDS,
    )
    if response.status_code == 400:
        # Name schon vergeben -- am wahrscheinlichsten, weil ein frueherer
        # Deregister-Aufruf nie ankam (Absturz, Netzwerkfehler) und der
        # alte Eintrag dieser selben Instanz noch dasteht. Kein Grund, die
        # Instanz deswegen nicht hochzufahren: sie ist ja da, nur die
        # Meldung bleibt der alte Eintrag.
        logger.warning("Registrierung abgelehnt (400): %s", response.text)
        return
    _check(response)
    logger.info("Instanz '%s' registriert: %s", name, response.json())


def deregister() -> None:
    """
    Meldet die Instanz ab. Fehlschlaege sind hier bewusst NICHT fatal (siehe
    "|| true" beim Aufruf in game-instance-entrypoint.sh): das laeuft beim
    Herunterfahren, und ein nicht erreichbares Backend soll das Beenden
    dieser Instanz nicht verhindern.
    """
    name: str = _env("RADISH_GAME_SERVER_NAME")
    backend_url: str = _env("RADISH_BACKEND_URL")

    token: str = _fetch_access_token()
    response: requests.Response = requests.delete(
        f"{backend_url}/api/servers/{name}/",
        headers=_backend_headers(token),
        timeout=TIMEOUT_SECONDS,
    )
    if response.status_code == 404:
        logger.warning("Instanz '%s' war nicht (mehr) registriert.", name)
        return
    _check(response)
    logger.info("Instanz '%s' deregistriert.", name)


def game_finished(winner: str | None, loser: str | None) -> None:
    """
    Meldet, dass das Spiel auf dieser Instanz vorbei ist: "winner" hat
    gewonnen, "loser" verloren, je ueber die Spieler-Id (die Kennung aus der
    Spielstart-Datei, im Backend Player.identifier). Bei einem Unentschieden
    beide None.

    Danach raeumt das Backend auf wie beim Verlassen: das Spiel verschwindet,
    der Server ist wieder frei, und es bricht das Spiel auf dieser Instanz ab
    (game/cancel/ an die Instanz-API, mit derselben Correlation-Id).

    409 heisst, auf dieser Instanz laeuft im Backend kein gestartetes Spiel
    (mehr) -- etwa weil das Ende schon gemeldet oder das Spiel verlassen
    wurde. Das ist kein Fehler: das Spiel ist so oder so vorbei. Jeder andere
    Fehlschlag endet mit einem Exit-Code ungleich 0, damit der Aufrufer es
    erneut versuchen kann.
    """
    name: str = _env("RADISH_GAME_SERVER_NAME")
    backend_url: str = _env("RADISH_BACKEND_URL")

    token: str = _fetch_access_token()
    response: requests.Response = requests.post(
        f"{backend_url}/api/servers/{name}/game-finished/",
        json={"winner": winner, "loser": loser, "game-instance": name},
        headers=_backend_headers(token),
        timeout=TIMEOUT_SECONDS,
    )
    if response.status_code == 409:
        logger.warning("Kein laufendes Spiel auf '%s' (409): %s", name, response.text)
        return
    _check(response)
    if winner is None:
        logger.info("Spielende auf '%s' gemeldet: unentschieden.", name)
    else:
        logger.info("Spielende auf '%s' gemeldet: %s gewinnt gegen %s.", name, winner, loser)


def _usage() -> None:
    logger.error(
        "Aufruf: %s register | deregister | game-finished <winner> <loser> | game-finished draw",
        sys.argv[0],
    )
    sys.exit(2)


def _run(arguments: list[str]) -> None:
    if arguments == ["register"]:
        register()
    elif arguments == ["deregister"]:
        deregister()
    elif arguments == ["game-finished", "draw"]:
        game_finished(None, None)
    elif len(arguments) == 3 and arguments[0] == "game-finished":
        game_finished(arguments[1], arguments[2])
    else:
        _usage()


def main() -> None:
    _configure_logging()
    try:
        _run(sys.argv[1:])
    except requests.RequestException as exc:
        # Nicht erreichbar, Zeitueberschreitung, kaputte Antwort: eine Zeile
        # statt eines Tracebacks, derselbe Exit-Code wie bei einer Ablehnung.
        logger.error("Backend oder Keycloak nicht erreichbar: %s", exc)
        sys.exit(1)


if __name__ == "__main__":
    main()
