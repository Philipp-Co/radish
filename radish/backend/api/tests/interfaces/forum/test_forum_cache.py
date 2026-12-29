from rest_framework import status
from rest_framework.test import APIClient

from api.tests.helpers import ADMIN_TOKEN
from api.tests.interfaces.forum.forum_test_case import ForumTestCase, forum_client
from api.tests.page_cache_test_case import PageCacheTestCase

CACHED_URLS: tuple[str, ...] = (
    "/api/forum/rules/",
    "/api/forum/rules/intro/",
    "/api/forum/consequences/",
    "/api/forum/topics/",
)


class ForumCacheRoleTests(PageCacheTestCase, ForumTestCase):
    """Auch was im Cache liegt, bekommt nur, wer es lesen darf."""

    def setUp(self) -> None:
        super().setUp()
        self.radish_admin: APIClient = forum_client("radish-admin", ADMIN_TOKEN)

    def test_gefuellter_cache_umgeht_die_rolle_nicht(self) -> None:
        url: str
        for url in CACHED_URLS:
            with self.subTest(url=url):
                self._check_roles(url)

    def _check_roles(self, url: str) -> None:
        self.assertEqual(self.anna.get(url).status_code, status.HTTP_200_OK)
        self.assert_cached(lambda: self.anna.get(url).json())

        self.assertEqual(self.forum_admin.get(url).status_code, status.HTTP_200_OK)
        self.assertEqual(self.radish_admin.get(url).status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(APIClient().get(url).status_code, status.HTTP_401_UNAUTHORIZED)
