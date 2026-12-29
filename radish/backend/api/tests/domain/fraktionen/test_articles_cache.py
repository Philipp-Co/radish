from collections.abc import Callable

from PIL import Image

from api.domain.fraktionen import article_images, articles
from api.tests.domain.forum.image_helpers import saved
from api.tests.page_cache_test_case import PageCacheTestCase


def _cached_documents() -> list[object]:
    return [articles.articles_of("Menschen"), articles.banner_ids()]


class ArticlesCacheTests(PageCacheTestCase):
    """Artikel und Banner kommen aus dem Cache und zeigen trotzdem jede Aenderung sofort."""

    def test_artikel_kommen_aus_dem_cache_und_zeigen_jede_aenderung(self) -> None:
        article_id: int = articles.create_article("faction", "Menschen", "", "Die Menschen.")["id"]
        png: bytes = saved(Image.new("L", (2, 2), 7))
        self.assert_cached(_cached_documents)

        change: Callable[[], object]
        for change in (
            lambda: articles.create_article("unit", "Menschen", "Trupp", "Ein Trupp."),
            lambda: articles.update_article(article_id, "faction", "Menschen", "", "Neuer Text."),
            lambda: article_images.set_image(article_id, png),
            lambda: article_images.remove_image(article_id),
            lambda: articles.delete_article(article_id),
        ):
            self.assert_shows_change(_cached_documents, change)
