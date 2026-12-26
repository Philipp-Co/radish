from django.conf import settings
from rest_framework.permissions import BasePermission
from rest_framework.request import Request
from rest_framework.views import APIView

from api.interfaces.auth.roles.realm_roles import request_has_role
from api.interfaces.player.roles.has_player_role import PLAYER_ROLE

FORUM_ADMIN_ROLE: str = "Admin-Forum"


class HasForumRole(BasePermission):
    """
    Laesst Nutzer mit der Keycloak-Realm-Rolle "Player" oder "Admin-Forum" durch,
    deren Token vom Frontend (Client "radish-web") stammt: "Admin-Forum" allein
    genuegt fuer alles, was Benutzer im Forum koennen. Gehoert immer zusammen mit
    IsAuthenticated an die View, wie HasPlayerRole.
    """

    message = "Erfordert die Keycloak-Rolle 'Player' oder 'Admin-Forum' über den Client 'radish-web'."

    def has_permission(self, request: Request, view: APIView) -> bool:
        """Ob die Anfrage eine der beiden Rollen ueber "radish-web" traegt."""
        return any(
            request_has_role(request, role, settings.KEYCLOAK_WEB_CLIENT_ID) for role in (PLAYER_ROLE, FORUM_ADMIN_ROLE)
        )
