# Bewusst aehnlich wie die Tests der anderen Module: sie sind unabhaengig
# voneinander und werden getrennt geprueft.
# pylint: disable=duplicate-code

from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from api.domain.datenschutz import details
from api.tests.helpers import TestResponse

PUBLIC_DATENSCHUTZ: str = "/api/public/datenschutz/"


class PublicDatenschutzTests(TestCase):
    """Die Werte liest jeder ohne Anmeldung, aendern laesst sich hier nichts (ADR 4)."""

    def test_jeder_liest_die_werte_auch_mit_ungueltigem_token(self) -> None:
        details.update({"officer_name": "Erika Beispiel"})
        with_invalid_token: APIClient = APIClient()
        with_invalid_token.credentials(HTTP_AUTHORIZATION="Bearer kein-echtes-token")
        client: APIClient
        for client in (APIClient(), with_invalid_token):
            with self.subTest(client=client):
                response: TestResponse = client.get(PUBLIC_DATENSCHUTZ)

                self.assertEqual(response.status_code, status.HTTP_200_OK)
                self.assertEqual(response.json(), details.current_document())

    def test_aendern_geht_hier_nicht(self) -> None:
        response: TestResponse = APIClient().patch(PUBLIC_DATENSCHUTZ, {"officer_name": "x"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
