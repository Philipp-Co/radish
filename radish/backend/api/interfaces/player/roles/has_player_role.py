from django.conf import settings
from rest_framework.permissions import BasePermission
from rest_framework.request import Request
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import Token

from api.interfaces.auth.roles.realm_roles import has_role, request_has_role

PLAYER_ROLE: str = "Player"


def has_player_role(token: Token | None) -> bool:
    """Ob das Token die Realm-Rolle "Player" traegt und von "radish-web" stammt.

    Auch fuer den WebSocket (consumers.py).

    Args:
        token: Das validierte Token; None ohne Anmeldung.

    Returns:
        False ohne Token, ohne die Rolle oder bei einem anderen Client.
    """
    return has_role(token, PLAYER_ROLE, settings.KEYCLOAK_WEB_CLIENT_ID)


class HasPlayerRole(BasePermission):
    """
    Laesst nur Nutzer mit der Keycloak-Realm-Rolle "Player" durch, deren
    Token vom Frontend (Client "radish-web") stammt.

    Gedacht fuer die client/-Endpunkte: die duerfen nur menschliche
    Spieler nutzen, keine technischen Server-Accounts (Rolle
    "Technischer-User-Server", siehe docker/keycloak/realm-radish.json).
    Setzt IsAuthenticated voraus -- ohne gueltiges Token gibt es kein
    request.auth und damit auch keine Rollen, aber diese Permission allein
    wuerde in dem Fall nur 403 statt 401 liefern. Deshalb immer zusammen
    mit IsAuthenticated einsetzen: permission_classes = [IsAuthenticated,
    HasPlayerRole].
    """

    message = "Erfordert die Keycloak-Rolle 'Player' über den Client 'radish-web'."

    def has_permission(self, request: Request, view: APIView) -> bool:
        """Ob die Anfrage die Rolle "Player" ueber "radish-web" traegt."""
        return request_has_role(request, PLAYER_ROLE, settings.KEYCLOAK_WEB_CLIENT_ID)
