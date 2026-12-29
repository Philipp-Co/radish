from datetime import timedelta

from django.utils import timezone
from rest_framework.test import APIClient

from api.domain.news import entries
from api.tests.page_cache_test_case import PageCacheTestCase


class PublicNewsCacheTests(PageCacheTestCase):
    """Ohne Anmeldung kommt ein Treffer ganz ohne Datenbank aus."""

    def test_zweites_lesen_fragt_die_datenbank_nicht(self) -> None:
        entries.create_entry("Neu", "Text", timezone.now() - timedelta(days=1))

        self.assert_cached(lambda: APIClient().get("/api/public/news/", {"page": 1}).json())
