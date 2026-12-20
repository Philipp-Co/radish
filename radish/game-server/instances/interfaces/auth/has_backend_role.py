"""
Permission der Instanz-API: nur das Backend darf Spiele starten und abbrechen.
"""

from typing import cast

from django.conf import settings
from rest_framework.permissions import BasePermission
from rest_framework.request import Request
from rest_framework.views import APIView

from instances.interfaces.auth.keycloak_authentication import KeycloakClaims, RealmAccess


class HasBackendRole(BasePermission):
    """
    Laesst nur Tokens mit der Realm-Rolle KEYCLOAK_BACKEND_ROLE durch, die vom
    Client KEYCLOAK_BACKEND_CLIENT_ID ("radish-backend", Klaim "azp") stammen
    -- die Rolle traegt allein dessen Service-Account
    (docker/keycloak/realm-radish.json). Wie HasServerRole im Backend
    (radish/backend/api/interfaces/servers/roles/has_server_role.py), nur in
    der Gegenrichtung; ADR 2.

    Ohne Anmeldung ist request.auth None: DRF antwortet dann mit 401, mit
    gueltigem Token ohne die Rolle mit 403.
    """

    message = (
        f"Erfordert die Keycloak-Rolle '{settings.KEYCLOAK_BACKEND_ROLE}' "
        f"über den Client '{settings.KEYCLOAK_BACKEND_CLIENT_ID}'."
    )

    def has_permission(self, request: Request, view: APIView) -> bool:
        """Ob das Token die Rolle des Backends traegt und vom Client des Backends stammt."""
        # DRF typisiert request.auth mit seinem eigenen authtoken-Token; hier
        # setzt es KeycloakJWTAuthentication, also die Klaims des Tokens.
        claims: KeycloakClaims | None = cast(KeycloakClaims | None, request.auth)
        if claims is None or claims.get("azp") != settings.KEYCLOAK_BACKEND_CLIENT_ID:
            return False
        realm_access: RealmAccess = claims.get("realm_access") or RealmAccess()
        return settings.KEYCLOAK_BACKEND_ROLE in (realm_access.get("roles") or [])
