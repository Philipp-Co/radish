from uuid import UUID

from django.test import TestCase
from PIL import Image
from rest_framework import status
from rest_framework.test import APIClient

from api.domain.fraktionen import article_images, articles
from api.models import Species
from api.tests.domain.forum.image_helpers import saved
from api.tests.helpers import (
    ADMIN_TOKEN,
    ARMY_ADMIN_TOKEN,
    FLUFF_ADMIN_TOKEN,
    FORUM_ADMIN_TOKEN,
    PLAYER_TOKEN,
    TestToken,
    User,
    authenticate,
)

ARTICLES_URL: str = "/api/fraktionen/admin/articles/"
FLUFF_ADMIN_ELSEWHERE: TestToken = {**FLUFF_ADMIN_TOKEN, "azp": "radish-game-server"}
PLAYER_ELSEWHERE: TestToken = {**PLAYER_TOKEN, "azp": "radish-game-server"}


def client_with(token: TestToken) -> APIClient:
    """Ein Client, der mit den Rollen des Tokens angemeldet ist."""
    client: APIClient = APIClient()
    authenticate(client, User.objects.get_or_create(username="jemand")[0], token)
    return client


class FraktionenRoleTests(TestCase):
    """Lesen duerfen "Player" und "Admin-Fluff", pflegen nur "Admin-Fluff", jeweils ueber radish-web."""

    def setUp(self) -> None:
        Species.objects.create(name="Menschen")
        article_id: int = articles.create_article("faction", "Menschen", "", "Die Menschen.")["id"]
        image_id: UUID | None = article_images.set_image(article_id, saved(Image.new("L", (2, 2))))["image_id"]
        self.reading: list[str] = [
            "/api/fraktionen/factions/",
            "/api/fraktionen/factions/Menschen/",
            f"/api/fraktionen/images/{image_id}/",
        ]
        self.maintaining: list[tuple[str, str]] = [
            ("get", ARTICLES_URL),
            ("post", ARTICLES_URL),
            ("put", f"{ARTICLES_URL}{article_id}/"),
            ("delete", f"{ARTICLES_URL}{article_id}/"),
            ("put", f"{ARTICLES_URL}{article_id}/image/"),
            ("delete", f"{ARTICLES_URL}{article_id}/image/"),
        ]

    def _assert_all(self, client: APIClient, requests: list[tuple[str, str]], expected: int) -> None:
        method: str
        url: str
        for method, url in requests:
            with self.subTest(method=method, url=url):
                self.assertEqual(getattr(client, method)(url).status_code, expected)

    def _reading(self) -> list[tuple[str, str]]:
        return [("get", url) for url in self.reading]

    def test_lesen(self) -> None:
        token: TestToken
        for token in (PLAYER_TOKEN, FLUFF_ADMIN_TOKEN):
            self._assert_all(client_with(token), self._reading(), status.HTTP_200_OK)
        for token in (ADMIN_TOKEN, ARMY_ADMIN_TOKEN, FORUM_ADMIN_TOKEN, PLAYER_ELSEWHERE, FLUFF_ADMIN_ELSEWHERE):
            self._assert_all(client_with(token), self._reading(), status.HTTP_403_FORBIDDEN)

    def test_pflegen(self) -> None:
        token: TestToken
        for token in (PLAYER_TOKEN, ADMIN_TOKEN, ARMY_ADMIN_TOKEN, FORUM_ADMIN_TOKEN, FLUFF_ADMIN_ELSEWHERE):
            self._assert_all(client_with(token), self.maintaining, status.HTTP_403_FORBIDDEN)

        self.assertEqual(client_with(FLUFF_ADMIN_TOKEN).get(ARTICLES_URL).status_code, status.HTTP_200_OK)
        self.assertEqual(len(articles.all_articles()), 1)

    def test_ohne_anmeldung(self) -> None:
        self._assert_all(APIClient(), self._reading() + self.maintaining, status.HTTP_401_UNAUTHORIZED)

    def test_admin_fluff_oeffnet_keinen_anderen_bereich(self) -> None:
        others: list[tuple[str, str]] = [
            ("get", "/api/admin/servers/"),
            ("get", "/api/armies/admin/catalog/species/"),
            ("get", "/api/client/catalog/"),
            ("get", "/api/forum/topics/"),
        ]
        self._assert_all(client_with(FLUFF_ADMIN_TOKEN), others, status.HTTP_403_FORBIDDEN)
