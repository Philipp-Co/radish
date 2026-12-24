from django.test import TestCase
from django.utils.dateparse import parse_datetime
from rest_framework import status
from rest_framework.test import APIClient

from api.domain.wanted import posts
from api.models.wanted import WantedPost
from api.tests.helpers import TestResponse, User

PUBLIC_WANTED: str = "/api/public/wanted/"


class PublicWantedTests(TestCase):
    """Die Beitraege von "Radish sucht" liest jeder ohne Anmeldung, aendern laesst sich hier nichts (ADR 4)."""

    def setUp(self) -> None:
        self.anonymous: APIClient = APIClient()

    def test_ohne_beitraege_ist_die_liste_leer(self) -> None:
        response: TestResponse = self.anonymous.get(PUBLIC_WANTED)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json(), {"posts": []})

    def test_jeder_liest_alle_beitraege_der_neueste_zuerst(self) -> None:
        first: WantedPost = posts.create_post("Grafiker", "Fuer Einheiten.\nGern Pixelart.")
        second: WantedPost = posts.create_post("Tester", "Fuer den Client.")

        response: TestResponse = self.anonymous.get(PUBLIC_WANTED)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        listed: list[dict[str, object]] = response.json()["posts"]
        self.assertEqual(
            [(post["id"], post["title"], post["text"]) for post in listed],
            [(second.id, "Tester", "Fuer den Client."), (first.id, "Grafiker", "Fuer Einheiten.\nGern Pixelart.")],
        )
        self.assertEqual(set(listed[0]), {"id", "title", "text", "created_at"})
        self.assertIsNotNone(parse_datetime(str(listed[0]["created_at"])))

    def test_ungueltiges_token_stoert_nicht(self) -> None:
        response: TestResponse = self.anonymous.get(PUBLIC_WANTED, HTTP_AUTHORIZATION="Bearer kein-echtes-token")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(User.objects.exists())

    def test_schreiben_geht_hier_nicht(self) -> None:
        method: str
        for method in ("post", "put", "patch", "delete"):
            with self.subTest(method=method):
                response: TestResponse = getattr(self.anonymous, method)(PUBLIC_WANTED, {"title": "x", "text": "y"})
                self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        self.assertFalse(WantedPost.objects.exists())
