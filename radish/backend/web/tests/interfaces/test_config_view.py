import json

from django.test import SimpleTestCase, override_settings

from web.tests.helpers import TestResponse


class FrontendConfigViewTests(SimpleTestCase):
    @override_settings(KEYCLOAK_ISSUER="https://radish.example/auth/realms/radish")
    def test_liefert_den_issuer_aus_den_settings(self) -> None:
        response: TestResponse = self.client.get("/config.json")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/json")
        self.assertEqual(
            json.loads(response.content), {"keycloak": {"issuer": "https://radish.example/auth/realms/radish"}}
        )

    def test_wird_bei_jeder_verwendung_nachgeprueft(self) -> None:
        response: TestResponse = self.client.get("/config.json")

        self.assertIn("no-cache", response["Cache-Control"])
