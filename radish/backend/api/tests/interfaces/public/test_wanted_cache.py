from rest_framework.test import APIClient

from api.domain.wanted import posts
from api.tests.page_cache_test_case import PageCacheTestCase


class PublicWantedCacheTests(PageCacheTestCase):
    """Ohne Anmeldung kommt ein Treffer ganz ohne Datenbank aus."""

    def test_zweites_lesen_fragt_die_datenbank_nicht(self) -> None:
        posts.create_post("Tester", "Fuer den Client.")

        self.assert_cached(lambda: APIClient().get("/api/public/wanted/").json())
