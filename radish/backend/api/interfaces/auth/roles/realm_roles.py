"""
Keycloak-Realm-Rollen fuer die eigenen DRF-Permissions, je eine pro
Bereich: HasPlayerRole (interfaces/player/), HasAdminRole
(interfaces/admin/), HasServerRole (interfaces/servers/).

Jeder Bereich verlangt die Rolle **und** den Client, der das Token angefordert
hat (Klaim "azp"), siehe docs/adrs/adr_2_tokens-an-den-anfordernden-client-binden.md.
Bekommt ein Service-Account versehentlich "Player", erreicht sein Token den
Spielerbereich trotzdem nicht, weil es nicht von "radish-web" kommt.

Die Rolle eines Nutzers steht nicht am Django-User (der hat nur username =
Keycloaks "sub", siehe keycloak.get_or_create_user_from_claims), sondern
ausschliesslich im validierten Access-Token selbst, in der Klaim
"realm_access.roles". KeycloakJWTAuthentication (siehe authentication.py)
sorgt dafuer, dass DRF dieses validierte Token als request.auth bereitstellt
-- genau das liest request_has_role hier aus. Beim WebSocket legt
KeycloakTokenAuthMiddleware (middleware.py) dasselbe Token als scope["auth"] ab.
"""

from typing import cast

from rest_framework.request import Request
from rest_framework_simplejwt.tokens import Token

from api.interfaces.auth.keycloak import RealmAccess


def request_has_role(request: Request, role: str, client_id: str) -> bool:
    """Ob das Token der Anfrage die Realm-Rolle traegt und vom Client client_id stammt.

    request.auth ist das simplejwt-Token-Objekt (rest_framework_simplejwt
    .tokens.Token), das sich wie ein Mapping auf seine JWT-Klaims verhaelt.
    Ohne erfolgreiche Authentifizierung ist request.auth None.

    Args:
        request: Die DRF-Anfrage, nach KeycloakJWTAuthentication.
        role: Die verlangte Realm-Rolle, z.B. "Player".
        client_id: Der Client, von dem das Token stammen muss (Klaim "azp").

    Returns:
        False ohne Token, ohne die Rolle oder bei einem anderen Client.
    """
    # DRF typisiert request.auth mit seinem eigenen authtoken-Token; hier
    # setzt es aber KeycloakJWTAuthentication, also ein simplejwt-Token.
    return has_role(cast(Token | None, request.auth), role, client_id)


def has_role(token: Token | None, role: str, client_id: str) -> bool:
    """Ob das validierte Token die Realm-Rolle traegt und vom Client client_id stammt.

    Fuer HTTP ueber request_has_role, fuer den WebSocket direkt aus
    scope["auth"] (middleware.py).

    Args:
        token: Das validierte Token; None ohne Anmeldung.
        role: Die verlangte Realm-Rolle, z.B. "Player".
        client_id: Der Client, von dem das Token stammen muss (Klaim "azp").

    Returns:
        False ohne Token, ohne die Rolle oder bei einem anderen Client.
    """
    if token is None:
        return False
    return token.get("azp") == client_id and role in realm_roles_of(token)


def realm_roles_of(token: Token | None) -> list[str]:
    """
    Die Realm-Rollen eines validierten Tokens, [] ohne Token. Welcher Client
    das Token angefordert hat, prueft erst has_role.
    """
    if token is None:
        return []
    # Token.get ist in simplejwt Any; der Klaim hat die Form von RealmAccess.
    # RealmAccess() ist zur Laufzeit dasselbe leere dict wie vorher "{}", ein
    # nacktes "{}" leitet mypy hinter "or" aber als dict[Any, Any] her.
    realm_access: RealmAccess = token.get("realm_access", {}) or RealmAccess()
    return realm_access.get("roles", []) or []
