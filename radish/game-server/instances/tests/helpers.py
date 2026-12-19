"""Gemeinsame Testdaten und Typen fuer die Tests unter instances/tests/."""

import time
from typing import TYPE_CHECKING
from unittest import mock

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from django.conf import settings
from rest_framework.test import APISimpleTestCase

from instances.domain.game_files import GameStartFile

# Was der DRF-Testclient zurueckgibt. Den Typ gibt es nur in den Stubs, zur
# Laufzeit werden Annotationen lokaler Variablen nicht ausgewertet.
if TYPE_CHECKING:
    from rest_framework.response import _MonkeyPatchedResponse as TestResponse
else:
    from rest_framework.response import Response

    TestResponse = Response

# Gekuerzt -- vollstaendig siehe radish/game/schema/spielstart.schema.json.
SPIELDATEN: GameStartFile = {
    "spieldaten": [
        {"name": "test-user", "kennung": "aB3xK9pQ", "armee": {"name": "A"}},
        {"name": "test-user-2", "kennung": "Zz1Yy2Xx", "armee": {"name": "B"}},
    ],
    "gelaende": [
        {"typ": "forest", "bewegung": -1, "deckung": 2, "unbegehbar": False},
    ],
}

# Die Karte, die der Host gewaehlt hat, als Weltdefinition ("welt" im Schema).
WELT: dict[str, object] = {
    "version": 1,
    "rows": [":^~", "+:_"],
    "heights": ["020", "100"],
    "victory_tiles": [{"x": 0, "y": 1}],
}
SPIELDATEN_MIT_WELT: GameStartFile = {**SPIELDATEN, "welt": WELT}

# Was das Backend schickt: die Spieldaten und daneben die geheimen Codes.
CODES: list[str] = ["1122334455667788", "99aabbccddeeff00"]
START: dict[str, object] = {**SPIELDATEN, "zugangscodes": CODES}
START_MIT_WELT: dict[str, object] = {**SPIELDATEN_MIT_WELT, "zugangscodes": CODES}


# Steht in den Tests fuer Keycloaks Signaturschluessel: Tokens damit signieren,
# und die Pruefung bekommt statt des JWKS-Abrufs den oeffentlichen Teil
# (siehe authenticate_as_backend).
SIGNING_KEY: rsa.RSAPrivateKey = rsa.generate_private_key(public_exponent=65537, key_size=2048)
SIGNING_KEY_PATH: str = "instances.interfaces.auth.keycloak_authentication._signing_key"


def backend_token(**claims: object) -> str:
    """
    Ein Access-Token, wie Keycloak es dem Service-Account von radish-backend
    ausstellt; claims ersetzt oder ergaenzt einzelne Klaims.
    """
    now: int = int(time.time())
    payload: dict[str, object] = {
        "iss": settings.KEYCLOAK_ISSUER,
        "aud": settings.KEYCLOAK_AUDIENCE,
        "sub": "0f6c1e2a-service-account-radish-backend",
        "azp": "radish-backend",
        "iat": now,
        "exp": now + 300,
        "realm_access": {"roles": [settings.KEYCLOAK_BACKEND_ROLE]},
        **claims,
    }
    return jwt.encode(payload, SIGNING_KEY, algorithm="RS256")


def authenticate_as_backend(test: APISimpleTestCase) -> None:
    """
    Meldet den Testclient als Backend an: gueltiges Token im Header und der
    Schluessel zur Pruefung, solange der Test laeuft.
    """
    test.enterContext(mock.patch(SIGNING_KEY_PATH, return_value=SIGNING_KEY.public_key()))
    test.client.credentials(HTTP_AUTHORIZATION=f"Bearer {backend_token()}")
