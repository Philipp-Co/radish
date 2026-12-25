# Bewusst aehnlich wie die Tests der anderen Module: sie sind unabhaengig
# voneinander und werden getrennt geprueft.
# pylint: disable=duplicate-code

from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from api.impressum.domain import details
from api.impressum.models import Impressum
from api.tests.helpers import ADMIN_TOKEN, PLAYER_TOKEN, TestResponse, User, authenticate

ADMIN_IMPRESSUM: str = "/api/admin/impressum/"


class AdminImpressumTests(TestCase):
    """Die Werte aendern darf nur ein Admin."""

    def setUp(self) -> None:
        self.as_admin: APIClient = APIClient()
        authenticate(self.as_admin, User.objects.create(username="admin"), ADMIN_TOKEN)

    def test_admin_aendert_nur_die_genannten_werte(self) -> None:
        details.update({"email": "a@example.com"})
        longest: str = "ü" * 128

        response: TestResponse = self.as_admin.patch(
            ADMIN_IMPRESSUM, {"name": f" {longest} ", "id": 7, "unbekannt": "x"}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json(), details.current_document())
        self.assertEqual((response.json()["name"], response.json()["email"]), (longest, "a@example.com"))
        self.assertEqual(Impressum.objects.count(), 1)

    def test_admin_leert_einen_wert(self) -> None:
        details.update({"name": "Erika Beispiel", "email": "a@example.com"})

        response: TestResponse = self.as_admin.patch(ADMIN_IMPRESSUM, {"name": "", "email": ""}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(set(details.current_document().values()), {""})

    def test_ungueltige_werte_sind_feldfehler(self) -> None:
        field: str
        value: str | None
        for field, value in (("name", "x" * 129), ("name", None), ("email", "keine-adresse")):
            with self.subTest(field=field, value=value):
                response: TestResponse = self.as_admin.patch(ADMIN_IMPRESSUM, {field: value}, format="json")

                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertEqual(set(response.json()), {field})
        self.assertFalse(Impressum.objects.exists())

    def test_player_und_anonyme_duerfen_nicht_aendern(self) -> None:
        as_player: APIClient = APIClient()
        authenticate(as_player, User.objects.create(username="player"), PLAYER_TOKEN)
        client: APIClient
        expected: int
        for client, expected in (
            (as_player, status.HTTP_403_FORBIDDEN),
            (APIClient(), status.HTTP_401_UNAUTHORIZED),
        ):
            with self.subTest(expected=expected):
                response: TestResponse = client.patch(ADMIN_IMPRESSUM, {"name": "x"}, format="json")

                self.assertEqual(response.status_code, expected)
        self.assertFalse(Impressum.objects.exists())
