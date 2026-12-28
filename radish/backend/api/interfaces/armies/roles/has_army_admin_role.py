from django.conf import settings
from rest_framework.permissions import BasePermission
from rest_framework.request import Request
from rest_framework.views import APIView

from api.interfaces.auth.roles.realm_roles import request_has_role


class HasArmyAdminRole(BasePermission):
    """
    Laesst nur Nutzer mit der Keycloak-Realm-Rolle "Admin-Armee" durch, deren
    Token vom Frontend (Client "radish-web") stammt. "Radish-Admin" genuegt nicht
    (ADR 8). Gehoert immer zusammen mit IsAuthenticated an die View.
    """

    message = "Erfordert die Keycloak-Rolle 'Admin-Armee' über den Client 'radish-web'."

    def has_permission(self, request: Request, view: APIView) -> bool:
        """Ob die Anfrage die Rolle "Admin-Armee" ueber "radish-web" traegt."""
        return request_has_role(request, "Admin-Armee", settings.KEYCLOAK_WEB_CLIENT_ID)
