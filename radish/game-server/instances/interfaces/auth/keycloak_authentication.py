"""
JWT-Authentifizierung der Instanz-API: nimmt nur Keycloak-Access-Tokens an.

Prueft dasselbe wie das Backend (radish/backend/api/interfaces/auth/authentication.py
mit SIMPLE_JWT in dessen config/settings.py): Signatur RS256 gegen Keycloaks
JWKS-Endpunkt, Ablauf, Issuer und Audience (KEYCLOAK_* in config/settings.py).
Welche Rolle das Token tragen muss, prueft HasBackendRole.

PyJWT direkt statt simplejwt wie im Backend: simplejwt importiert
django.contrib.auth samt Models und braeuchte damit eine Datenbank, die der
game-server nicht hat. Einen Django-User gibt es hier deshalb auch nicht;
request.user ist ein ServiceAccount, request.auth sind die Klaims des Tokens.
"""

import functools
from dataclasses import dataclass
from typing import TypedDict, cast

import jwt
from django.conf import settings
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.request import Request

# Der Abruf der Schluessel blockiert die Anfrage; Keycloak liegt im selben Netz.
JWKS_TIMEOUT_SECONDS = 5


class RealmAccess(TypedDict, total=False):
    """Die Klaim "realm_access" eines Keycloak-Tokens."""

    roles: list[str]


class KeycloakClaims(TypedDict, total=False):
    """Die Klaims eines Keycloak-Access-Tokens, soweit die Instanz-API sie liest."""

    sub: str
    azp: str
    realm_access: RealmAccess


@dataclass(frozen=True)
class ServiceAccount:
    """
    Wer die Instanz-API aufruft: der Service-Account hinter dem Token, ohne
    Django-User. is_authenticated braucht DRF (z.B. fuer das Throttling).
    """

    sub: str
    client_id: str
    is_authenticated: bool = True


@functools.cache
def _jwks_client() -> jwt.PyJWKClient:
    """Ein Client je Prozess: er haelt die Schluessel im Speicher und fragt Keycloak nur bei neuer Key-Id."""
    return jwt.PyJWKClient(settings.KEYCLOAK_JWK_URL, cache_keys=True, timeout=JWKS_TIMEOUT_SECONDS)


def _signing_key(token: str) -> jwt.PyJWK:
    """Der oeffentliche Schluessel, mit dem Keycloak das Token signiert hat (nach dessen "kid")."""
    return _jwks_client().get_signing_key_from_jwt(token)


def decode_token(token: str) -> KeycloakClaims:
    """
    Prueft das Token und gibt seine Klaims zurueck. Wirft jwt.PyJWTError, wenn
    es nicht von Keycloak stammt, abgelaufen ist, einen anderen Issuer oder
    eine andere Audience traegt -- oder wenn Keycloaks Schluessel nicht zu
    holen sind (PyJWKClientError ist ebenfalls ein PyJWTError).
    """
    # jwt.decode gibt dict[str, Any]; die Form steht in KeycloakClaims.
    return cast(
        KeycloakClaims,
        jwt.decode(
            token,
            _signing_key(token),
            algorithms=["RS256"],
            audience=settings.KEYCLOAK_AUDIENCE,
            issuer=settings.KEYCLOAK_ISSUER,
            options={"require": ["exp", "iss", "aud", "sub"]},
        ),
    )


def _bearer_token(request: Request) -> str | None:
    """Das Token aus "Authorization: Bearer <token>"; None ohne Header. Ein anderes Schema ist ein Fehler."""
    header: str = request.META.get("HTTP_AUTHORIZATION", "")
    if not header:
        return None
    scheme: str
    token: str
    scheme, _, token = header.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        raise AuthenticationFailed("Erwartet wird 'Authorization: Bearer <token>'.")
    return token.strip()


class KeycloakJWTAuthentication(BaseAuthentication):
    """
    Meldet den Aufrufer mit seinem Keycloak-Token an. Ohne Header gibt es keine
    Anmeldung (None) -- dann lehnt die Permission mit 401 ab; ein ungueltiges
    Token ist sofort 401.
    """

    def authenticate(self, request: Request) -> tuple[ServiceAccount, KeycloakClaims] | None:
        token: str | None = _bearer_token(request)
        if token is None:
            return None
        try:
            claims: KeycloakClaims = decode_token(token)
        except jwt.PyJWTError as exc:
            raise AuthenticationFailed(f"Token abgelehnt: {exc}") from exc
        return ServiceAccount(sub=claims.get("sub", ""), client_id=claims.get("azp", "")), claims

    def authenticate_header(self, request: Request) -> str:
        """Fuer den WWW-Authenticate-Header; ohne ihn machte DRF aus 401 ein 403."""
        return 'Bearer realm="radish-game-server"'
