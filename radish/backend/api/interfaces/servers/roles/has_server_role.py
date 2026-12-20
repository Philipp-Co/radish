from django.conf import settings
from rest_framework.permissions import BasePermission
from rest_framework.request import Request
from rest_framework.views import APIView

from api.interfaces.auth.roles.realm_roles import request_has_role


class HasServerRole(BasePermission):
    """
    Laesst nur Nutzer mit der Keycloak-Realm-Rolle "Technischer-User-Server"
    durch, deren Token vom Client "radish-game-server" stammt -- den
    Service-Account der Game-Server (siehe docker/keycloak/realm-radish.json).

    Gedacht fuer Endpunkte, mit denen eine Spielinstanz den Zustand eines
    Spiels aendert (siehe server_views.GameFinishedView): ein Spieler darf
    nicht selbst erklaeren, dass ein Spiel vorbei ist.

    Wie HasPlayerRole nur zusammen mit IsAuthenticated: permission_classes =
    [IsAuthenticated, HasServerRole].
    """

    message = "Erfordert die Keycloak-Rolle 'Technischer-User-Server' über den Client 'radish-game-server'."

    def has_permission(self, request: Request, view: APIView) -> bool:
        """Ob die Anfrage die Rolle "Technischer-User-Server" ueber "radish-game-server" traegt."""
        return request_has_role(request, "Technischer-User-Server", settings.KEYCLOAK_GAME_SERVER_CLIENT_ID)
