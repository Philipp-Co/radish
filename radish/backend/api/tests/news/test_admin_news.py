# Bewusst aehnlich wie die Tests von "Radish sucht": beide Subsysteme sind
# unabhaengig voneinander und werden getrennt geprueft.
# pylint: disable=duplicate-code

from datetime import datetime, timedelta

from django.test import TestCase
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework import status
from rest_framework.test import APIClient

from api.news.domain import entries
from api.news.models import NewsEntry
from api.tests.helpers import ADMIN_TOKEN, PLAYER_TOKEN, TestResponse, User, authenticate

ADMIN_NEWS: str = "/api/admin/news/"
TOMORROW: datetime = timezone.now() + timedelta(days=1)


def _detail(entry_id: int) -> str:
    return f"{ADMIN_NEWS}{entry_id}/"


class AdminNewsTests(TestCase):
    """Alle News sehen, auch geplante, und sie anlegen, aendern und loeschen darf nur ein Admin."""

    def setUp(self) -> None:
        self.entry: NewsEntry = entries.create_entry("Patch 1", "Neue Karte.", timezone.now())
        self.as_admin: APIClient = APIClient()
        authenticate(self.as_admin, User.objects.create(username="admin"), ADMIN_TOKEN)

    def assert_only_the_first_entry_unchanged(self) -> None:
        """Gespeichert ist allein der Eintrag aus setUp, so wie er angelegt wurde."""
        self.assertEqual(
            list(NewsEntry.objects.values_list("id", "title", "text")), [(self.entry.id, "Patch 1", "Neue Karte.")]
        )

    def test_admin_sieht_auch_geplante_eintraege(self) -> None:
        planned: NewsEntry = entries.create_entry("Patch 2", "Neue Einheit.", TOMORROW)

        response: TestResponse = self.as_admin.get(ADMIN_NEWS)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([entry["id"] for entry in response.json()["news"]], [planned.id, self.entry.id])
        self.assertEqual(response.json()["count"], 2)

    def test_admin_legt_einen_eintrag_an(self) -> None:
        # Titel und Text in der laengsten erlaubten Form.
        title: str = "ü" * 128
        text: str = "Zeile 1\n" + "ü" * 4088

        response: TestResponse = self.as_admin.post(
            ADMIN_NEWS, {"title": f" {title} ", "text": text, "published_at": TOMORROW}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        created: NewsEntry = entries.all_page(None)[0]
        self.assertEqual((created.title, created.text, created.published_at), (title, text, TOMORROW))
        self.assertEqual(set(response.json()), {"id", "title", "text", "published_at"})
        self.assertEqual(response.json()["id"], created.id)
        self.assertEqual(TOMORROW, parse_datetime(response.json()["published_at"]))

    def test_admin_aendert_titel_text_und_datum_sonst_nichts(self) -> None:
        response: TestResponse = self.as_admin.put(
            _detail(self.entry.id),
            {
                "title": "Patch 2",
                "text": "Neue Einheit.",
                "published_at": TOMORROW,
                "id": 99,
                "created_at": "2000-01-01T00:00:00Z",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()["title"], "Patch 2")
        self.assertEqual(
            list(NewsEntry.objects.values_list("id", "title", "text", "published_at", "created_at")),
            [(self.entry.id, "Patch 2", "Neue Einheit.", TOMORROW, self.entry.created_at)],
        )

    def test_admin_loescht_einen_eintrag(self) -> None:
        response: TestResponse = self.as_admin.delete(_detail(self.entry.id))

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(NewsEntry.objects.exists())

    def test_unbekannter_eintrag_ist_404(self) -> None:
        entry_id: int
        # Auch eine Id, die in keine bigint-Spalte passt.
        for entry_id in (self.entry.id + 1, 2**63):
            with self.subTest(entry_id=entry_id):
                changed: TestResponse = self.as_admin.put(
                    _detail(entry_id),
                    {"title": "Patch 2", "text": "Neue Einheit.", "published_at": TOMORROW},
                    format="json",
                )
                deleted: TestResponse = self.as_admin.delete(_detail(entry_id))
                self.assertEqual(changed.status_code, status.HTTP_404_NOT_FOUND)
                self.assertEqual(deleted.status_code, status.HTTP_404_NOT_FOUND)
                self.assertEqual(set(changed.json()), {"detail"})
        self.assert_only_the_first_entry_unchanged()

    def test_ungueltige_eingaben_sind_feldfehler(self) -> None:
        field: str
        value: str
        for field, value in (
            ("title", "  "),
            ("title", "x" * 129),
            ("text", ""),
            ("text", "x" * 4097),
            ("published_at", ""),
            ("published_at", "morgen"),
        ):
            payload: dict[str, str] = {
                "title": "Patch 2", "text": "Neue Einheit.", "published_at": TOMORROW.isoformat(), field: value
            }
            with self.subTest(field=field, length=len(value)):
                created: TestResponse = self.as_admin.post(ADMIN_NEWS, payload, format="json")
                changed: TestResponse = self.as_admin.put(_detail(self.entry.id), payload, format="json")
                self.assertEqual(created.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertEqual(changed.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertEqual(set(created.json()), {field})
        self.assert_only_the_first_entry_unchanged()

    def test_ohne_datum_wird_nichts_gespeichert(self) -> None:
        response: TestResponse = self.as_admin.post(
            ADMIN_NEWS, {"title": "Patch 2", "text": "Neue Einheit."}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(set(response.json()), {"published_at"})
        self.assert_only_the_first_entry_unchanged()

    def test_ohne_admin_rolle_geht_nichts(self) -> None:
        as_player: APIClient = APIClient()
        authenticate(as_player, User.objects.create(username="player"), PLAYER_TOKEN)
        client: APIClient
        expected: int
        for client, expected in (
            (as_player, status.HTTP_403_FORBIDDEN),
            (APIClient(), status.HTTP_401_UNAUTHORIZED),
        ):
            payload: dict[str, str] = {"title": "Patch 2", "text": "Neue Einheit."}
            with self.subTest(expected=expected):
                self.assertEqual(client.get(ADMIN_NEWS).status_code, expected)
                self.assertEqual(client.post(ADMIN_NEWS, payload, format="json").status_code, expected)
                self.assertEqual(client.put(_detail(self.entry.id), payload, format="json").status_code, expected)
                self.assertEqual(client.delete(_detail(self.entry.id)).status_code, expected)
        self.assert_only_the_first_entry_unchanged()
