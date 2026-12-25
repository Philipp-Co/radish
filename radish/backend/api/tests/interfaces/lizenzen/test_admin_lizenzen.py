# Bewusst aehnlich wie die Tests der anderen Module: sie sind unabhaengig
# voneinander und werden getrennt geprueft.
# pylint: disable=duplicate-code

from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from api.domain.lizenzen import licenses
from api.models.lizenzen import License
from api.tests.helpers import ADMIN_TOKEN, PLAYER_TOKEN, TestResponse, User, authenticate

ADMIN_LICENSES: str = "/api/admin/lizenzen/"
RXJS: dict[str, str] = {
    "name": "RxJS",
    "usage": "Frontend",
    "license": "Apache-2.0",
    "license_url": "https://example.com/LICENSE.txt",
}


def _detail(license_id: int) -> str:
    return f"{ADMIN_LICENSES}{license_id}/"


class AdminLicenseTests(TestCase):
    """Lizenzen hinzufuegen und entfernen darf nur ein Admin."""

    def setUp(self) -> None:
        self.first: licenses.LicenseDocument = licenses.add_license("Exo 2", "Schrift", "OFL", "/fonts/exo2/OFL.txt")
        self.as_admin: APIClient = APIClient()
        authenticate(self.as_admin, User.objects.create(username="admin"), ADMIN_TOKEN)

    def test_admin_fuegt_eine_lizenz_am_ende_hinzu(self) -> None:
        response: TestResponse = self.as_admin.post(ADMIN_LICENSES, RXJS, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.json(), {"id": response.json()["id"], **RXJS})
        self.assertEqual(licenses.all_documents(), [self.first, response.json()])

    def test_lizenztext_darf_auf_dem_eigenen_server_liegen(self) -> None:
        response: TestResponse = self.as_admin.post(
            ADMIN_LICENSES, RXJS | {"license_url": "/fonts/michroma/OFL.txt"}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_ungueltige_werte_sind_feldfehler(self) -> None:
        field: str
        value: str
        for field, value in (
            ("name", ""),
            ("usage", " "),
            ("license", "x" * 129),
            ("license_url", ""),
            ("license_url", "javascript:alert(1)"),
            ("license_url", "//example.com/LICENSE"),
            ("license_url", "/\\example.com/LICENSE"),
            ("license_url", "https://example.com/" + "x" * 512),
        ):
            with self.subTest(field=field, value=value):
                response: TestResponse = self.as_admin.post(ADMIN_LICENSES, RXJS | {field: value}, format="json")

                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertEqual(set(response.json()), {field})
        self.assertEqual(licenses.all_documents(), [self.first])

    def test_admin_entfernt_eine_lizenz(self) -> None:
        response: TestResponse = self.as_admin.delete(_detail(self.first["id"]))

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(License.objects.exists())

    def test_unbekannte_lizenz_ist_404(self) -> None:
        license_id: int
        # Auch eine Id, die in keine bigint-Spalte passt.
        for license_id in (self.first["id"] + 1, 2**63):
            with self.subTest(license_id=license_id):
                response: TestResponse = self.as_admin.delete(_detail(license_id))

                self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
                self.assertEqual(response.json(), {"detail": "Diese Lizenz gibt es nicht."})

    def test_player_und_anonyme_duerfen_nichts_aendern(self) -> None:
        as_player: APIClient = APIClient()
        authenticate(as_player, User.objects.create(username="player"), PLAYER_TOKEN)
        client: APIClient
        expected: int
        for client, expected in (
            (as_player, status.HTTP_403_FORBIDDEN),
            (APIClient(), status.HTTP_401_UNAUTHORIZED),
        ):
            with self.subTest(expected=expected):
                added: TestResponse = client.post(ADMIN_LICENSES, RXJS, format="json")
                removed: TestResponse = client.delete(_detail(self.first["id"]))

                self.assertEqual((added.status_code, removed.status_code), (expected, expected))
        self.assertEqual(licenses.all_documents(), [self.first])
