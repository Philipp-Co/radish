# Bewusst aehnlich wie die Tests der anderen Module: sie sind unabhaengig
# voneinander und werden getrennt geprueft.
# pylint: disable=duplicate-code

from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from api.domain.lizenzen import licenses
from api.tests.helpers import TestResponse

PUBLIC_LICENSES: str = "/api/public/lizenzen/"


class PublicLicenseTests(TestCase):
    """Die Lizenzen liest jeder ohne Anmeldung, aendern laesst sich hier nichts (ADR 4)."""

    def test_anfangs_ist_die_liste_leer(self) -> None:
        response: TestResponse = APIClient().get(PUBLIC_LICENSES)

        self.assertEqual((response.status_code, response.json()), (status.HTTP_200_OK, []))

    def test_jeder_liest_alle_in_der_reihenfolge_des_hinzufuegens(self) -> None:
        added: list[licenses.LicenseDocument] = [
            licenses.add_license(name, "Frontend", "MIT", "https://example.com/") for name in ("tslib", "Angular")
        ]
        with_invalid_token: APIClient = APIClient()
        with_invalid_token.credentials(HTTP_AUTHORIZATION="Bearer kein-echtes-token")
        client: APIClient
        for client in (APIClient(), with_invalid_token):
            with self.subTest(client=client):
                response: TestResponse = client.get(PUBLIC_LICENSES)

                self.assertEqual((response.status_code, response.json()), (status.HTTP_200_OK, added))

    def test_hinzufuegen_geht_hier_nicht(self) -> None:
        response: TestResponse = APIClient().post(PUBLIC_LICENSES, {}, format="json")

        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
