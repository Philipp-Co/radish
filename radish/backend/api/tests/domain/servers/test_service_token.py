# Die Mock-Parameter setzen die @mock.patch-Dekoratoren der Klasse in jeden
# Test ein, auch dort, wo der Test sie nicht braucht.
# pylint: disable=unused-argument

from unittest import mock

import requests
from django.test import SimpleTestCase, override_settings

from api.domain.servers import service_token


@override_settings(
    KEYCLOAK_INTERNAL_BASE_URL="http://keycloak:8080",
    KEYCLOAK_REALM="radish",
    KEYCLOAK_CLIENT_ID="radish-backend",
    KEYCLOAK_CLIENT_SECRET="geheim",
)
@mock.patch("api.domain.servers.service_token.time.monotonic", return_value=1000.0)
@mock.patch("api.domain.servers.service_token.requests.post")
class ServiceTokenTests(SimpleTestCase):
    """service_token.access_token: Client-Credentials bei Keycloak, zwischengespeichert je Prozess."""

    def setUp(self) -> None:
        service_token.forget()
        self.addCleanup(service_token.forget)

    @staticmethod
    def token_response(token: str, expires_in: int = 300) -> mock.Mock:
        response: mock.Mock = mock.Mock(ok=True)
        response.json.return_value = {"access_token": token, "expires_in": expires_in, "token_type": "Bearer"}
        return response

    def test_holt_token_per_client_credentials(self, post: mock.MagicMock, monotonic: mock.MagicMock) -> None:
        post.return_value = self.token_response("token-1")

        self.assertEqual(service_token.access_token(), "token-1")

        post.assert_called_once()
        self.assertEqual(
            post.call_args.args[0], "http://keycloak:8080/realms/radish/protocol/openid-connect/token"
        )
        self.assertEqual(
            post.call_args.kwargs["data"],
            {"grant_type": "client_credentials", "client_id": "radish-backend", "client_secret": "geheim"},
        )

    def test_token_wird_wiederverwendet(self, post: mock.MagicMock, monotonic: mock.MagicMock) -> None:
        post.return_value = self.token_response("token-1")
        service_token.access_token()
        # Noch mehr als EXPIRY_MARGIN_SECONDS vor Ablauf.
        monotonic.return_value = 1000.0 + 300 - service_token.EXPIRY_MARGIN_SECONDS - 1

        self.assertEqual(service_token.access_token(), "token-1")
        post.assert_called_once()

    def test_token_wird_kurz_vor_ablauf_erneuert(self, post: mock.MagicMock, monotonic: mock.MagicMock) -> None:
        post.side_effect = [self.token_response("token-1"), self.token_response("token-2")]
        service_token.access_token()
        monotonic.return_value = 1000.0 + 300 - service_token.EXPIRY_MARGIN_SECONDS

        self.assertEqual(service_token.access_token(), "token-2")
        self.assertEqual(post.call_count, 2)

    def test_forget_holt_ein_neues_token(self, post: mock.MagicMock, monotonic: mock.MagicMock) -> None:
        post.side_effect = [self.token_response("token-1"), self.token_response("token-2")]
        service_token.access_token()
        service_token.forget()

        self.assertEqual(service_token.access_token(), "token-2")

    def test_keycloak_lehnt_ab(self, post: mock.MagicMock, monotonic: mock.MagicMock) -> None:
        post.return_value = mock.Mock(ok=False, status_code=401, text='{"error":"unauthorized_client"}')

        with self.assertRaises(service_token.ServiceTokenError):
            service_token.access_token()

    def test_keycloak_nicht_erreichbar(self, post: mock.MagicMock, monotonic: mock.MagicMock) -> None:
        post.side_effect = requests.ConnectionError("keycloak: Name does not resolve")

        with self.assertRaises(service_token.ServiceTokenError):
            service_token.access_token()
