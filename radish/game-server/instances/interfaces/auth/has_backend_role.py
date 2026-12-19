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
    Laesst nur Tokens mit der Realm-Rolle KEYCLOAK_BACKEND_ROLE durch -- die
    traegt allein der Service-Account des Clients "radish-backend"
    (docker/keycloak/realm-radish.json). Wie HasServerRole im Backend
    (radish/backend/api/interfaces/servers/roles/has_server_role.py), nur in
    der Gegenrichtung.

    Ohne Anmeldung ist request.auth None: DRF antwortet dann mit 401, mit
    gueltigem Token ohne die Rolle mit 403.
    """

    message = f"Erfordert die Keycloak-Rolle '{settings.KEYCLOAK_BACKEND_ROLE}'."

    def has_permission(self, request: Request, view: APIView) -> bool:
        # DRF typisiert request.auth mit seinem eigenen authtoken-Token; hier
        # setzt es KeycloakJWTAuthentication, also die Klaims des Tokens.
        claims: KeycloakClaims | None = cast(KeycloakClaims | None, request.auth)
        if claims is None:
            return False
        realm_access: RealmAccess = claims.get("realm_access") or RealmAccess()
        return settings.KEYCLOAK_BACKEND_ROLE in (realm_access.get("roles") or [])
