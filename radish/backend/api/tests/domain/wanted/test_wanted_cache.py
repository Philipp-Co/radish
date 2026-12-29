from collections.abc import Callable

from api.domain.wanted import posts
from api.tests.page_cache_test_case import PageCacheTestCase


class WantedCacheTests(PageCacheTestCase):
    """Die Beitraege kommen aus dem Cache und zeigen trotzdem jede Aenderung sofort."""

    def test_beitraege_kommen_aus_dem_cache_und_zeigen_jede_aenderung(self) -> None:
        post_id: int = posts.create_post("Tester", "Fuer den Client.").id
        self.assert_cached(posts.all_documents)

        change: Callable[[], object]
        for change in (
            lambda: posts.create_post("Zeichner", "Fuer die Einheiten."),
            lambda: posts.update_post(post_id, "Tester", "Fuer den Server."),
            lambda: posts.delete_post(post_id),
        ):
            self.assert_shows_change(posts.all_documents, change)
