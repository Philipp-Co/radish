from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from PIL import Image
from rest_framework import status
from rest_framework.test import APIClient

from api.tests.domain.forum.image_helpers import saved
from api.tests.helpers import FLUFF_ADMIN_TOKEN, TestResponse, User, authenticate

ARTICLES_URL: str = "/api/fraktionen/admin/articles/"
FACTION: dict[str, str] = {"kind": "faction", "faction": "Menschen", "text": "Die Menschen."}
SQUAD: dict[str, str] = {"kind": "unit", "faction": "Menschen", "name": "Trupp", "text": "Ein Trupp."}


class ArticleAdminTests(TestCase):
    """Wer "Admin-Fluff" hat, pflegt Texte und Bilder der Fraktionen und ihres Arsenals."""

    def setUp(self) -> None:
        self.admin: APIClient = APIClient()
        authenticate(self.admin, User.objects.create(username="fluff-admin"), FLUFF_ADMIN_TOKEN)

    def _create(self, article: dict[str, str]) -> str:
        response: TestResponse = self.admin.post(ARTICLES_URL, article, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        return f"{ARTICLES_URL}{response.json()['id']}/"

    def _upload(self, url: str, data: bytes) -> TestResponse:
        # Name und Content-Type luegen: beides zaehlt nicht.
        file: SimpleUploadedFile = SimpleUploadedFile("../boese.html", data, content_type="text/html")
        return self.admin.put(f"{url}image/", {"file": file}, format="multipart")

    def test_anlegen_aendern_auflisten_loeschen(self) -> None:
        faction_url: str = self._create(FACTION)
        squad_url: str = self._create(SQUAD)

        changed: TestResponse = self.admin.put(squad_url, {**SQUAD, "text": "Neu."}, format="json")

        self.assertEqual(changed.status_code, status.HTTP_200_OK)
        listed: list[dict[str, object]] = self.admin.get(ARTICLES_URL).json()["articles"]
        self.assertEqual([entry["name"] for entry in listed], ["", "Trupp"])
        self.assertEqual(listed[1], changed.json())
        self.assertEqual(set(listed[0]), {"id", "kind", "faction", "name", "text", "image_id"})
        self.assertEqual(self.admin.delete(faction_url).status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(self.admin.delete(faction_url).status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(len(self.admin.get(ARTICLES_URL).json()["articles"]), 1)

    def test_falsche_eingaben_nennen_das_feld(self) -> None:
        self._create(SQUAD)
        article: dict[str, str]
        field: str
        expected: int
        for article, field, expected in (
            ({**SQUAD, "kind": "tier"}, "kind", status.HTTP_400_BAD_REQUEST),
            ({**SQUAD, "faction": " "}, "faction", status.HTTP_400_BAD_REQUEST),
            ({**SQUAD, "name": ""}, "name", status.HTTP_400_BAD_REQUEST),
            ({**SQUAD, "text": "x" * 2049}, "text", status.HTTP_400_BAD_REQUEST),
            ({**FACTION, "text": "x" * 8193}, "text", status.HTTP_400_BAD_REQUEST),
            (SQUAD, "name", status.HTTP_409_CONFLICT),
        ):
            with self.subTest(field=field, status=expected):
                response: TestResponse = self.admin.post(ARTICLES_URL, article, format="json")
                self.assertEqual((response.status_code, set(response.json())), (expected, {field}))

    def test_bild_setzen_und_entfernen(self) -> None:
        url: str = self._create(SQUAD)

        uploaded: TestResponse = self._upload(url, saved(Image.new("L", (2, 2), 7)))

        self.assertEqual(uploaded.status_code, status.HTTP_200_OK, uploaded.data)
        self.assertIsNotNone(uploaded.json()["image_id"])
        self.assertEqual(self._upload(url, b"GIF89a").json(), {"file": ["Keine lesbare PNG-Datei."]})
        self.assertEqual(self.admin.delete(f"{url}image/").status_code, status.HTTP_204_NO_CONTENT)
        self.assertIsNone(self.admin.get(ARTICLES_URL).json()["articles"][0]["image_id"])

    def test_groesse_der_bilder_je_art(self) -> None:
        megabyte: int = 1024 * 1024
        faction_url: str = self._create(FACTION)
        squad_url: str = self._create(SQUAD)

        self.assertEqual(
            self._upload(squad_url, b"x" * (5 * megabyte + 1)).json(), {"file": ["Höchstens 5 MB je Bild."]}
        )
        self.assertEqual(
            self._upload(faction_url, b"x" * (20 * megabyte + 1)).json(), {"file": ["Höchstens 20 MB je Bild."]}
        )
        # Genau an der Grenze scheitert es erst daran, dass es keine PNG ist.
        self.assertEqual(
            self._upload(faction_url, b"x" * (20 * megabyte)).json(), {"file": ["Keine lesbare PNG-Datei."]}
        )
