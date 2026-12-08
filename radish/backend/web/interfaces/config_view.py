"""
Die Laufzeit-Konfiguration des Angular-Frontends unter "/config.json".

Das Frontend laedt sie vor dem Start (radish/frontend/src/app/core/runtime-config.ts)
und meldet sich bei dem Keycloak an, das hier steht. Die Adresse kommt aus der
Umgebung des Backends (RADISH_KEYCLOAK_BASE_URL, RADISH_KEYCLOAK_REALM, siehe
config/settings.py) und nicht aus dem Angular-Build: dasselbe Image laeuft so
lokal und auf jedem Server.
"""

from typing import TypedDict

from django.conf import settings
from django.http import HttpRequest, JsonResponse
from django.utils.cache import patch_cache_control


class KeycloakConfig(TypedDict):
    """Wo sich der Browser anmeldet."""

    issuer: str


class FrontendConfig(TypedDict):
    """Was das Frontend unter /config.json erwartet (RuntimeConfig im Frontend)."""

    keycloak: KeycloakConfig


def frontend_config(request: HttpRequest) -> JsonResponse:
    """
    Der Issuer des Realms, wie er im "iss"-Klaim der Tokens steht. Ohne festen
    Hash im Namen, deshalb bei jeder Verwendung nachgeprueft (no-cache) wie
    index.html.
    """
    config: FrontendConfig = {"keycloak": {"issuer": settings.KEYCLOAK_ISSUER}}
    response: JsonResponse = JsonResponse(config)
    patch_cache_control(response, no_cache=True)
    return response
