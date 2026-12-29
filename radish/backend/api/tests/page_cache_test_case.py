from collections.abc import Callable

from django.core.cache import caches
from django.test import TestCase, override_settings

from config import cache_config


@override_settings(CACHES=cache_config.CACHES)
class PageCacheTestCase(TestCase):
    """Tests mit eingeschaltetem und zu Beginn leerem Cache fuer Seiten (api/domain/caching.py)."""

    def setUp(self) -> None:
        super().setUp()
        caches["pages"].clear()

    def assert_cached(self, read: Callable[[], object]) -> None:
        """Prueft, dass das zweite Lesen dasselbe liefert, ohne die Datenbank zu fragen."""
        first: object = read()
        with self.assertNumQueries(0):
            self.assertEqual(read(), first)

    def assert_shows_change(self, read: Callable[[], object], change: Callable[[], object]) -> None:
        """Prueft, dass eine Aenderung gleich danach zu sehen ist, obwohl der alte Stand im Cache lag.

        Args:
            read: Liest das gecachte Dokument.
            change: Aendert es; muss ein anderes ergeben.
        """
        before: object = read()
        with self.captureOnCommitCallbacks(execute=True):
            change()
        after: object = read()
        self.assertNotEqual(after, before)
        caches["pages"].clear()
        self.assertEqual(after, read(), "Aus dem Cache kam etwas anderes als aus der Datenbank.")
