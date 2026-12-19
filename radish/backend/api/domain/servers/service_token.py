"""
Das Access-Token, mit dem sich das Backend an der Instanz-API der game-server
ausweist (siehe instance_client.py und radish/game-server/instances/interfaces/auth/).

Client-Credentials-Grant gegen Keycloak mit dem vertraulichen Client
"radish-backend" (KEYCLOAK_CLIENT_ID/_SECRET in config/settings.py). Sein
Service-Account traegt die Realm-Rolle "Technischer-User-Backend", und ein
Audience-Mapper schreibt "aud": "radish-game-server" ins Token (siehe
docker/keycloak/realm-radish.json) -- beides prueft die Instanz-API.
Dasselbe Verfahren wie in der Gegenrichtung, wo sich die Instanzen mit dem
Client "radish-game-server" beim Backend melden (docker/game-server/register_instance.py).

Das Token gilt einige Minuten (Keycloaks Access Token Lifespan). Es wird je
Prozess zwischengespeichert und kurz vor Ablauf neu geholt, damit nicht jeder
Spielstart einen zusaetzlichen Aufruf an Keycloak kostet.
"""

import threading
import time
from dataclasses import dataclass
from typing import TypedDict

import requests
from django.conf import settings

# Wie TIMEOUT_SECONDS in instance_client.py: der Aufruf blockiert die Anfrage des Hosts.
TIMEOUT_SECONDS = 5
# So viele Sekunden vor Ablauf gilt ein Token schon als abgelaufen: es soll
# nicht zwischen Abholen hier und Pruefen auf der Instanz verfallen.
EXPIRY_MARGIN_SECONDS = 30


class ServiceTokenError(Exception):
    """Keycloak war nicht erreichbar oder hat kein Token ausgestellt."""


class _TokenResponse(TypedDict):
    """Was Keycloaks Token-Endpunkt beim Client-Credentials-Grant liefert, soweit es hier zaehlt."""

    access_token: str
    expires_in: int


@dataclass(frozen=True)
class _CachedToken:
    access_token: str
    # time.monotonic(), ab dem das Token neu geholt wird.
    renew_at: float


# Nur ein Halter fuer Zustand je Prozess, ohne Methoden (statt einer globalen Variable).
# pylint: disable-next=too-few-public-methods
class _Cache:
    """Das Token je Prozess, ueber alle Anfragen hinweg; lock schuetzt es vor parallelen Anfragen."""

    lock: threading.Lock = threading.Lock()
    token: _CachedToken | None = None


def _token_endpoint() -> str:
    # Ein Aufruf von Server zu Server, also ueber die interne Adresse (wie der
    # JWKS-Abruf, siehe KEYCLOAK_INTERNAL_BASE_URL in config/settings.py).
    return (
        f"{settings.KEYCLOAK_INTERNAL_BASE_URL}/realms/{settings.KEYCLOAK_REALM}"
        "/protocol/openid-connect/token"
    )


def _fetch() -> _CachedToken:
    """Holt ein neues Token bei Keycloak; wirft ServiceTokenError."""
    try:
        response: requests.Response = requests.post(
            _token_endpoint(),
            data={
                "grant_type": "client_credentials",
                "client_id": settings.KEYCLOAK_CLIENT_ID,
                "client_secret": settings.KEYCLOAK_CLIENT_SECRET,
            },
            timeout=TIMEOUT_SECONDS,
        )
    except requests.RequestException as exc:
        raise ServiceTokenError(f"Keycloak nicht erreichbar: {exc}") from exc
    if not response.ok:
        raise ServiceTokenError(f"Keycloak stellt kein Token aus ({response.status_code}): {response.text}")
    body: _TokenResponse = response.json()
    return _CachedToken(
        access_token=body["access_token"],
        renew_at=time.monotonic() + body["expires_in"] - EXPIRY_MARGIN_SECONDS,
    )


def access_token() -> str:
    """Ein gueltiges Access-Token fuer die Instanz-API; wirft ServiceTokenError."""
    with _Cache.lock:
        if _Cache.token is None or time.monotonic() >= _Cache.token.renew_at:
            _Cache.token = _fetch()
        return _Cache.token.access_token


def forget() -> None:
    """Verwirft das zwischengespeicherte Token, etwa wenn die Instanz es abgelehnt hat (oder in Tests)."""
    with _Cache.lock:
        _Cache.token = None
