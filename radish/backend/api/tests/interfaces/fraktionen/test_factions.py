from unittest import mock
from urllib.parse import quote
from uuid import UUID, uuid4

from PIL import Image
from rest_framework import status

from api.domain.fraktionen import article_images, articles
from api.models import Species
from api.tests.army_test_case import ArmyTestCase
from api.tests.domain.forum.image_helpers import saved
from api.tests.helpers import TestResponse, find_by

FACTIONS_URL: str = "/api/fraktionen/factions/"


class FactionTests(ArmyTestCase):
    """Spieler lesen je Fraktion die Werte des Armeekatalogs mit den Texten und Bildern der Admins."""

    def _article(self, kind: str, name: str, text: str, faction: str = "Menschen") -> int:
        return articles.create_article(kind, faction, name, text)["id"]

    def _image(self, article_id: int) -> UUID:
        image_id: UUID | None = article_images.set_image(article_id, saved(Image.new("L", (2, 2), 7)))["image_id"]
        assert image_id is not None
        return image_id

    def test_liste_nennt_jede_fraktion_auch_ohne_artikel(self) -> None:
        banner: UUID = self._image(self._article("faction", "", "Die Menschen."))
        self._article("faction", "", "Im Katalog gibt es sie nicht.", "Zwerge")

        self.assertEqual(
            self.client.get(FACTIONS_URL).json(),
            {"factions": [{"name": "Fremde", "image_id": None}, {"name": "Menschen", "image_id": str(banner)}]},
        )

    def test_seite_verbindet_katalog_und_artikel(self) -> None:
        self._article("faction", "", "Die Menschen.")
        portrait: UUID = self._image(self._article("unit", "Trupp", "Ein Trupp."))
        # Gleicher Name, andere Art bzw. andere Fraktion: gehoert nicht zum Trupp.
        self._article("weapon", "Trupp", "Verwaist.")
        self._article("unit", "Trupp", "Fremder Trupp.", "Fremde")

        response: TestResponse = self.client.get(f"{FACTIONS_URL}Menschen/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        page: dict[str, object] = response.json()
        self.assertEqual(set(page), {"name", "text", "image_id", "units", "weapons", "equipment"})
        self.assertEqual((page["name"], page["text"], page["image_id"]), ("Menschen", "Die Menschen.", None))
        squad: dict[str, object] = find_by(response.json()["units"], name="Trupp")
        self.assertEqual((squad["text"], squad["image_id"], squad["movement"]), ("Ein Trupp.", str(portrait), 6))
        self.assertIn(self.rifle.pk, response.json()["units"][2]["weapon_ids"])
        rifle: dict[str, object] = find_by(response.json()["weapons"], name="Gewehr")
        self.assertEqual((rifle["text"], rifle["image_id"], rifle["max_range"]), ("", None, 24))
        self.assertNotIn("Verwaist.", response.content.decode())

    def test_name_mit_umlaut_oder_schraegstrich(self) -> None:
        name: str
        for name in ("Käfer & Söhne", "Stadt/Land", "admin"):
            with self.subTest(name=name):
                Species.objects.create(name=name)
                response: TestResponse = self.client.get(f"{FACTIONS_URL}{quote(name, safe='')}/")
                self.assertEqual((response.status_code, response.json()["name"]), (status.HTTP_200_OK, name))

    def test_unbekannte_fraktion(self) -> None:
        response: TestResponse = self.client.get(f"{FACTIONS_URL}Zwerge/")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(response.json(), {"detail": "„Zwerge“ steht nicht im Armeekatalog."})

    def test_nullbyte_im_namen_ist_nicht_gefunden(self) -> None:
        # Postgres nimmt das Zeichen in keinem Text an, die Abfrage scheiterte sonst mit 500.
        self.assertEqual(self.client.get(f"{FACTIONS_URL}%00/").status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(self.client.get(f"{FACTIONS_URL}Mensch%00en/").status_code, status.HTTP_404_NOT_FOUND)

    def test_bild_laden_und_beim_zweiten_mal_nicht_uebertragen(self) -> None:
        article_id: int = self._article("faction", "", "")
        image_id: UUID = self._image(article_id)
        url: str = f"/api/fraktionen/images/{image_id}/"

        image: TestResponse = self.client.get(url)

        self.assertEqual(image.status_code, status.HTTP_200_OK)
        self.assertEqual(image.content, article_images.article_image(image_id))
        self.assertEqual(image["Content-Type"], "image/png")
        self.assertEqual(image["X-Content-Type-Options"], "nosniff")
        self.assertEqual(image["Cache-Control"], "private, no-cache")
        with mock.patch("api.domain.fraktionen.article_images.article_image") as loaded:
            again: TestResponse = self.client.get(url, HTTP_IF_NONE_MATCH=image["ETag"])
        self.assertEqual((again.status_code, again.content), (status.HTTP_304_NOT_MODIFIED, b""))
        loaded.assert_not_called()

        article_images.remove_image(article_id)
        self.assertEqual(
            self.client.get(url, HTTP_IF_NONE_MATCH=image["ETag"]).status_code, status.HTTP_404_NOT_FOUND
        )
        self.assertEqual(self.client.get(f"/api/fraktionen/images/{uuid4()}/").status_code, status.HTTP_404_NOT_FOUND)
