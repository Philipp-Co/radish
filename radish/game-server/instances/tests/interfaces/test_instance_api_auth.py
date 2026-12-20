"""
Die Auth der Instanz-API (InstanceAPIView): nur Keycloak-Tokens des Backends
mit dessen Rolle. Am Abbruch-Endpunkt geprueft, er steht fuer beide.
"""

# Die Mock-Parameter setzt der @mock.patch-Dekorator der Klasse in jeden
# Test ein, auch dort, wo der Test ihn nicht braucht.
# pylint: disable=unused-argument

import time
from unittest import mock

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APISimpleTestCase

from instances.tests.helpers import SIGNING_KEY, SIGNING_KEY_PATH, TestResponse, backend_token


@mock.patch(SIGNING_KEY_PATH, return_value=SIGNING_KEY.public_key())
@mock.patch("instances.interfaces.game_cancel_view.cancel_game")
class InstanceApiAuthTests(APISimpleTestCase):
    def setUp(self) -> None:
        self.url = reverse("instances:game-cancel", args=["game-instance-1"])

    def post_with(self, authorization: str) -> TestResponse:
        self.client.credentials(HTTP_AUTHORIZATION=authorization)
        response: TestResponse = self.client.post(self.url)
        return response

    def test_token_des_backends_wird_angenommen(self, cancel_game: mock.MagicMock, signing_key: mock.MagicMock) -> None:
        response: TestResponse = self.post_with(f"Bearer {backend_token()}")
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        cancel_game.assert_called_once_with("game-instance-1")

    def test_ohne_token_401(self, cancel_game: mock.MagicMock, signing_key: mock.MagicMock) -> None:
        response: TestResponse = self.client.post(self.url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertIn("Bearer", response.headers["WWW-Authenticate"])
        cancel_game.assert_not_called()

    def test_anderes_schema_401(self, cancel_game: mock.MagicMock, signing_key: mock.MagicMock) -> None:
        header: str
        for header in (f"Basic {backend_token()}", "Bearer", "Bearer   "):
            response: TestResponse = self.post_with(header)
            self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED, header)
        cancel_game.assert_not_called()

    def test_abgelehnte_tokens_401(self, cancel_game: mock.MagicMock, signing_key: mock.MagicMock) -> None:
        now: int = int(time.time())
        foreign_key: rsa.RSAPrivateKey = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        tokens: dict[str, str] = {
            "kein JWT": "kein-jwt",
            "fremder Schluessel": jwt.encode({"sub": "x"}, foreign_key, algorithm="RS256"),
            "HS256 statt RS256": jwt.encode({"sub": "x"}, "geheim-und-lang-genug-fuer-hs256-32b", algorithm="HS256"),
            "abgelaufen": backend_token(iat=now - 600, exp=now - 300),
            "anderer Issuer": backend_token(iss="http://evil.example/realms/radish"),
            # So sehen die Tokens des Service-Accounts radish-game-server aus.
            "andere Audience": backend_token(aud="radish-backend"),
            "ohne sub": backend_token(sub=None),
        }
        name: str
        token: str
        for name, token in tokens.items():
            response: TestResponse = self.post_with(f"Bearer {token}")
            self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED, name)
        cancel_game.assert_not_called()

    def test_keycloak_nicht_erreichbar_401(
        self, cancel_game: mock.MagicMock, signing_key: mock.MagicMock
    ) -> None:
        signing_key.side_effect = jwt.PyJWKClientConnectionError("Keycloak nicht erreichbar")
        response: TestResponse = self.post_with(f"Bearer {backend_token()}")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        cancel_game.assert_not_called()

    def test_token_ohne_backend_rolle_403(
        self, cancel_game: mock.MagicMock, signing_key: mock.MagicMock
    ) -> None:
        realm_access: object
        for realm_access in ({"roles": ["Technischer-User-Server", "Player"]}, {"roles": []}, {}, None):
            response: TestResponse = self.post_with(f"Bearer {backend_token(realm_access=realm_access)}")
            self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN, realm_access)
        cancel_game.assert_not_called()

    def test_backend_rolle_von_fremdem_client_403(
        self, cancel_game: mock.MagicMock, signing_key: mock.MagicMock
    ) -> None:
        # Die Rolle des Backends reicht nur im Token von radish-backend (ADR 2).
        azp: object
        for azp in ("radish-game-server", "radish-web", None):
            response: TestResponse = self.post_with(f"Bearer {backend_token(azp=azp)}")
            self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN, azp)
        cancel_game.assert_not_called()
