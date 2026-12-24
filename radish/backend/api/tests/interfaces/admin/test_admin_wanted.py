from django.test import TestCase
from django.utils.dateparse import parse_datetime
from rest_framework import status
from rest_framework.test import APIClient

from api.domain.wanted import posts
from api.models.wanted import WantedPost
from api.tests.helpers import ADMIN_TOKEN, PLAYER_TOKEN, TestResponse, User, authenticate

ADMIN_WANTED: str = "/api/admin/wanted/"


def _detail(post_id: int) -> str:
    return f"{ADMIN_WANTED}{post_id}/"


class AdminWantedTests(TestCase):
    """Beitraege unter "Radish sucht" anlegen, aendern und loeschen darf nur ein Admin."""

    def setUp(self) -> None:
        self.post: WantedPost = posts.create_post("Grafiker", "Fuer Einheiten.")
        self.as_admin: APIClient = APIClient()
        authenticate(self.as_admin, User.objects.create(username="admin"), ADMIN_TOKEN)

    def assert_only_the_first_post_unchanged(self) -> None:
        """Gespeichert ist allein der Beitrag aus setUp, so wie er angelegt wurde."""
        self.assertEqual(
            list(WantedPost.objects.values_list("id", "title", "text")),
            [(self.post.id, "Grafiker", "Fuer Einheiten.")],
        )

    def test_admin_legt_einen_beitrag_an(self) -> None:
        response: TestResponse = self.as_admin.post(
            ADMIN_WANTED, {"title": " Tester ", "text": "Zeile 1\nZeile 2"}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        created: WantedPost = posts.all_posts()[0]
        self.assertEqual((created.title, created.text), ("Tester", "Zeile 1\nZeile 2"))
        self.assertEqual(set(response.json()), {"id", "title", "text", "created_at"})
        self.assertEqual(response.json()["id"], created.id)
        self.assertIsNotNone(parse_datetime(response.json()["created_at"]))

    def test_admin_aendert_nur_titel_und_text(self) -> None:
        response: TestResponse = self.as_admin.put(
            _detail(self.post.id),
            {"title": "Musiker", "text": "Fuer das Menue.", "id": 99, "created_at": "2000-01-01T00:00:00Z"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()["title"], "Musiker")
        self.assertEqual(
            list(WantedPost.objects.values_list("id", "title", "text", "created_at")),
            [(self.post.id, "Musiker", "Fuer das Menue.", self.post.created_at)],
        )

    def test_admin_loescht_einen_beitrag(self) -> None:
        response: TestResponse = self.as_admin.delete(_detail(self.post.id))

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(WantedPost.objects.exists())

    def test_unbekannter_beitrag_ist_404(self) -> None:
        post_id: int
        # Auch eine Id, die in keine bigint-Spalte passt.
        for post_id in (self.post.id + 1, 2**63):
            with self.subTest(post_id=post_id):
                changed: TestResponse = self.as_admin.put(
                    _detail(post_id), {"title": "Musiker", "text": "Fuer das Menue."}, format="json"
                )
                deleted: TestResponse = self.as_admin.delete(_detail(post_id))
                self.assertEqual(changed.status_code, status.HTTP_404_NOT_FOUND)
                self.assertEqual(deleted.status_code, status.HTTP_404_NOT_FOUND)
                self.assertEqual(set(changed.json()), {"detail"})
        self.assert_only_the_first_post_unchanged()

    def test_leere_und_zu_lange_eingaben_sind_feldfehler(self) -> None:
        field: str
        value: str
        for field, value in (("title", "  "), ("title", "x" * 129), ("text", ""), ("text", "x" * 1025)):
            payload: dict[str, str] = {"title": "Musiker", "text": "Fuer das Menue.", field: value}
            with self.subTest(field=field, length=len(value)):
                created: TestResponse = self.as_admin.post(ADMIN_WANTED, payload, format="json")
                changed: TestResponse = self.as_admin.put(_detail(self.post.id), payload, format="json")
                self.assertEqual(created.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertEqual(changed.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertEqual(set(created.json()), {field})
        self.assert_only_the_first_post_unchanged()

    def test_laengste_erlaubte_eingabe_wird_gespeichert(self) -> None:
        response: TestResponse = self.as_admin.post(
            ADMIN_WANTED, {"title": "ü" * 128, "text": "ü" * 1024}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_ohne_admin_rolle_wird_nichts_geaendert(self) -> None:
        as_player: APIClient = APIClient()
        authenticate(as_player, User.objects.create(username="player"), PLAYER_TOKEN)
        client: APIClient
        expected: int
        for client, expected in (
            (as_player, status.HTTP_403_FORBIDDEN),
            (APIClient(), status.HTTP_401_UNAUTHORIZED),
        ):
            payload: dict[str, str] = {"title": "Musiker", "text": "Fuer das Menue."}
            with self.subTest(expected=expected):
                self.assertEqual(client.post(ADMIN_WANTED, payload, format="json").status_code, expected)
                self.assertEqual(client.put(_detail(self.post.id), payload, format="json").status_code, expected)
                self.assertEqual(client.delete(_detail(self.post.id)).status_code, expected)
        self.assert_only_the_first_post_unchanged()
