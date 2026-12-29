from django.conf import settings
from rest_framework.permissions import BasePermission
from rest_framework.request import Request
from rest_framework.views import APIView

from api.interfaces.auth.roles.realm_roles import request_has_role
from api.interfaces.fraktionen.roles.has_fluff_admin_role import FLUFF_ADMIN_ROLE
from api.interfaces.player.roles.has_player_role import PLAYER_ROLE


class HasFraktionenRole(BasePermission):
    """
    Laesst Nutzer mit der Keycloak-Realm-Rolle "Player" oder "Admin-Fluff" durch, deren
    Token vom Frontend (Client "radish-web") stammt: Wer die Seiten pflegt, sieht sie
    auch ohne "Player". Gehoert immer zusammen mit IsAuthenticated an die View.
    """

    message = "Erfordert die Keycloak-Rolle 'Player' oder 'Admin-Fluff' über den Client 'radish-web'."

    def has_permission(self, request: Request, view: APIView) -> bool:
        """Ob die Anfrage eine der beiden Rollen ueber "radish-web" traegt."""
        return any(
            request_has_role(request, role, settings.KEYCLOAK_WEB_CLIENT_ID) for role in (PLAYER_ROLE, FLUFF_ADMIN_ROLE)
        )
