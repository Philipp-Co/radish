# Bewusst aehnlich wie die Tests von "Radish sucht": beide Subsysteme sind
# unabhaengig voneinander und werden getrennt geprueft.
# pylint: disable=duplicate-code

from datetime import datetime, timedelta

from django.test import TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from api.news.domain import entries
from api.news.models import NewsEntry
from api.tests.helpers import TestResponse, User

PUBLIC_NEWS: str = "/api/public/news/"
NOW: datetime = timezone.now()


class PublicNewsTests(TestCase):
    """Die News liest jeder seitenweise und ohne Anmeldung, aendern laesst sich hier nichts (ADR 4)."""

    def setUp(self) -> None:
        self.anonymous: APIClient = APIClient()

    def test_ohne_veroeffentlichte_eintraege_ist_die_seite_leer(self) -> None:
        entries.create_entry("Patch 1", "Neue Karte.", NOW + timedelta(days=1))

        response: TestResponse = self.anonymous.get(PUBLIC_NEWS)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json(), {"news": [], "count": 0, "page": 1, "page_size": 20})

    def test_jeder_blaettert_durch_alle_eintraege(self) -> None:
        ids: list[int] = [entries.create_entry(f"Patch {number}", "Zeile 1\nZeile 2", NOW).id for number in range(21)]
        requested: str
        delivered: int
        listed: list[int]
        # Ungueltige Seiten ergeben die erste, zu grosse die letzte.
        for requested, delivered, listed in (
            ("", 1, ids[:0:-1]),
            ("?page=2", 2, ids[:1]),
            ("?page=9", 2, ids[:1]),
            ("?page=abc", 1, ids[:0:-1]),
        ):
            with self.subTest(requested=requested):
                response: TestResponse = self.anonymous.get(PUBLIC_NEWS + requested)
                self.assertEqual(response.status_code, status.HTTP_200_OK)
                self.assertEqual([entry["id"] for entry in response.json()["news"]], listed)
                self.assertEqual(response.json()["page"], delivered)
                self.assertEqual(response.json()["count"], 21)
                self.assertEqual(set(response.json()["news"][0]), {"id", "title", "text", "published_at"})
                self.assertEqual(response.json()["news"][0]["text"], "Zeile 1\nZeile 2")

    def test_ungueltiges_token_stoert_nicht(self) -> None:
        response: TestResponse = self.anonymous.get(PUBLIC_NEWS, HTTP_AUTHORIZATION="Bearer kein-echtes-token")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(User.objects.exists())

    def test_schreiben_geht_hier_nicht(self) -> None:
        method: str
        for method in ("post", "put", "patch", "delete"):
            with self.subTest(method=method):
                response: TestResponse = getattr(self.anonymous, method)(PUBLIC_NEWS, {"title": "x", "text": "y"})
                self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        self.assertFalse(NewsEntry.objects.exists())
