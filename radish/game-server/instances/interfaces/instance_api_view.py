"""
Gemeinsame Basis der Instanz-Endpunkte (siehe die Klasse selbst).
"""

from rest_framework.views import APIView

from instances.interfaces.auth.has_backend_role import HasBackendRole
from instances.interfaces.auth.keycloak_authentication import KeycloakJWTAuthentication


class InstanceAPIView(APIView):
    """
    Gemeinsame Basis aller Instanz-Endpunkte, damit die Auth an genau einer
    Stelle haengt.

    Nur das Backend darf die Instanzen steuern: es schickt ein Keycloak-Token
    seines Service-Accounts (radish/backend/api/domain/servers/service_token.py),
    hier geprueft von KeycloakJWTAuthentication und HasBackendRole. Ohne
    SessionAuthentication erzwingt DRF kein CSRF -- die Aufrufe kommen von
    Server zu Server, nicht aus einem Browser.
    """

    authentication_classes = [KeycloakJWTAuthentication]
    permission_classes = [HasBackendRole]
