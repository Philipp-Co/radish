from django.conf import settings
from rest_framework.permissions import BasePermission
from rest_framework.request import Request
from rest_framework.views import APIView

from api.interfaces.auth.roles.realm_roles import request_has_role

FLUFF_ADMIN_ROLE: str = "Admin-Fluff"


class HasFluffAdminRole(BasePermission):
    """
    Laesst nur Nutzer mit der Keycloak-Realm-Rolle "Admin-Fluff" durch, deren
    Token vom Frontend (Client "radish-web") stammt. "Radish-Admin" genuegt nicht
    (ADR 8). Gehoert immer zusammen mit IsAuthenticated an die View.
    """

    message = "Erfordert die Keycloak-Rolle 'Admin-Fluff' über den Client 'radish-web'."

    def has_permission(self, request: Request, view: APIView) -> bool:
        """Ob die Anfrage die Rolle "Admin-Fluff" ueber "radish-web" traegt."""
        return request_has_role(request, FLUFF_ADMIN_ROLE, settings.KEYCLOAK_WEB_CLIENT_ID)
