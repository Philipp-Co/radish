"""
Laesst die Tests ohne den Cache fuer Seiten laufen (TEST_RUNNER in config/settings.py).

Er liegt im Speicher und ueberlebt den einzelnen Test, und in einem TestCase laeuft
transaction.on_commit nicht: Ein Test saehe sonst, was ein anderer gelesen hat. Wer den
Cache testet, schaltet ihn mit override_settings(CACHES=cache_config.CACHES) ein und
leert ihn in setUp.
"""

from django.conf import settings
from django.test.runner import DiscoverRunner, ParallelTestSuite
from django.test.utils import override_settings


def _disable_page_cache() -> None:
    # Nie zurueckgestellt: Nach dem Lauf endet der Prozess.
    override_settings(
        CACHES={**settings.CACHES, "pages": {"BACKEND": "django.core.cache.backends.dummy.DummyCache"}}
    ).enable()


class RadishParallelTestSuite(ParallelTestSuite):
    """Mit --parallel laedt auf macOS jeder Prozess die Settings neu, also schaltet auch jeder den Cache ab."""

    process_setup = _disable_page_cache


class RadishTestRunner(DiscoverRunner):
    """Djangos Test-Runner, nur ohne den Cache "pages"."""

    parallel_test_suite = RadishParallelTestSuite

    def setup_test_environment(self, **kwargs: object) -> None:
        """Schaltet den Cache fuer den ganzen Lauf ab."""
        super().setup_test_environment(**kwargs)
        _disable_page_cache()
