"""
Keycloak-Nutzer in Django: die Claims eines validierten Access-Tokens und der
Django-User dazu. Das Backend ist reiner Resource-Server -- angemeldet wird im
Frontend (PKCE, Client "radish-web"); geprueft wird das Token in
authentication.py.
"""

from typing import NotRequired, TypedDict

from django.contrib.auth import get_user_model

# Nur fuer Type Hints: das Projekt nutzt Djangos Standard-User-Model (kein
# AUTH_USER_MODEL), get_user_model() liefert also genau diese Klasse.
# pylint: disable-next=imported-auth-user
from django.contrib.auth.models import User


class RealmAccess(TypedDict):
    """Keycloaks Klaim "realm_access"; roles wird defensiv mit .get gelesen."""

    roles: NotRequired[list[str]]


class KeycloakClaims(TypedDict):
    """
    Claims eines Keycloak-Nutzers aus dem payload eines validierten
    Access-Tokens. Sicher ist nur "sub", alles andere haengt an Scopes und
    Mappern im Realm.
    """

    sub: str
    # Der Client, der das Token angefordert hat (z.B. "radish-web").
    azp: NotRequired[str]
    email: NotRequired[str]
    email_verified: NotRequired[bool]
    preferred_username: NotRequired[str]
    name: NotRequired[str]
    given_name: NotRequired[str]
    family_name: NotRequired[str]
    realm_access: NotRequired[RealmAccess]


def get_or_create_user_from_claims(claims: KeycloakClaims) -> User:
    """
    Legt bei Bedarf einen Django-User zu den Claims eines Keycloak-Tokens an
    (username = sub) oder findet den bestehenden. Genutzt von
    KeycloakJWTAuthentication (authentication.py), fuer HTTP wie fuer den
    WebSocket (middleware.py) -- Keycloak ist die Quelle der Wahrheit fuer die
    Identitaet, nicht die lokale User-Tabelle.
    """
    user_model: type[User] = get_user_model()
    sub: str = claims["sub"]
    user: User
    user, _ = user_model.objects.get_or_create(
        username=sub,
        defaults={"email": claims.get("email", "")},
    )
    return user
