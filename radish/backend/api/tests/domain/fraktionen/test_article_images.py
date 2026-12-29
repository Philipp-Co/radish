from unittest import mock
from uuid import UUID, uuid4

from django.db import connection
from django.test import TestCase, TransactionTestCase
from PIL import Image

from api.domain.errors import Invalid, NotFound
from api.domain.fraktionen import article_images, articles
from api.domain.fraktionen.article_images import ImageLimits
from api.domain.fraktionen.articles import ArticleDocument
from api.domain.images import clean_png
from api.models.fraktionen import Article
from api.tests.domain.forum.image_helpers import saved

CLEAN_PNG: str = "api.domain.fraktionen.article_images.clean_png"


class ArticleImageTests(TestCase):
    """Je Artikel ein Bild, neu kodiert; mit jedem neuen Bild wechselt seine Id."""

    def setUp(self) -> None:
        self.faction_id: int = articles.create_article("faction", "Menschen", "", "Die Menschen.")["id"]
        self.squad_id: int = articles.create_article("unit", "Menschen", "Trupp", "Ein Trupp.")["id"]
        self.png: bytes = saved(Image.new("L", (2, 2), 7), dpi=(72, 72))

    def _set(self, article_id: int, data: bytes | None = None) -> UUID:
        image_id: UUID | None = article_images.set_image(article_id, data or self.png)["image_id"]
        assert image_id is not None
        return image_id

    def test_gespeichert_wird_das_neu_kodierte_bild(self) -> None:
        image_id: UUID = self._set(self.faction_id)

        self.assertEqual(article_images.article_image(image_id), clean_png(self.png))
        self.assertNotEqual(clean_png(self.png), self.png)
        self.assertEqual(articles.banner_ids(), {"Menschen": image_id})

    def test_ein_neues_bild_ersetzt_das_alte(self) -> None:
        old: UUID = self._set(self.squad_id)
        new: UUID = self._set(self.squad_id, saved(Image.new("L", (3, 3), 9)))

        self.assertNotEqual(old, new)
        article_images.check_image_exists(new)
        with self.assertRaises(NotFound):
            article_images.article_image(old)

    def test_den_text_aendern_laesst_das_bild_stehen(self) -> None:
        image_id: UUID = self._set(self.squad_id)

        changed: ArticleDocument = articles.update_article(self.squad_id, "unit", "Menschen", "Trupp", "Neu.")

        self.assertEqual(changed["image_id"], image_id)
        article_images.check_image_exists(image_id)

    def test_entfernen_geht_auch_ohne_bild(self) -> None:
        image_id: UUID = self._set(self.squad_id)

        article_images.remove_image(self.squad_id)
        article_images.remove_image(self.squad_id)

        self.assertIsNone(articles.article(self.squad_id)["image_id"])
        with self.assertRaises(NotFound):
            article_images.check_image_exists(image_id)

    def test_das_banner_darf_groesser_sein(self) -> None:
        size: int = len(self.png)
        with (
            mock.patch("api.domain.fraktionen.article_images.BANNER_LIMITS", ImageLimits(size, 1024)),
            mock.patch("api.domain.fraktionen.article_images.ENTRY_LIMITS", ImageLimits(size - 1, 1024)),
        ):
            self._set(self.faction_id)
            with self.assertRaises(Invalid) as raised:
                self._set(self.squad_id)

        self.assertEqual(raised.exception.field, "file")

    def test_kaputtes_bild_laesst_das_alte_stehen(self) -> None:
        image_id: UUID = self._set(self.squad_id)

        with self.assertRaises(Invalid):
            self._set(self.squad_id, b"kein Bild")

        article_images.check_image_exists(image_id)

    def test_artikel_verschwindet_waehrend_des_neukodierens(self) -> None:
        def delete_article(data: bytes, _encoded_bytes_max: int) -> bytes:
            articles.delete_article(self.squad_id)
            return data

        with mock.patch(CLEAN_PNG, side_effect=delete_article), self.assertRaises(NotFound):
            self._set(self.squad_id)

        self.assertEqual(Article.objects.count(), 1)

    def test_unbekanntes_ist_nicht_gefunden(self) -> None:
        with mock.patch(CLEAN_PNG) as clean, self.assertRaises(NotFound):
            self._set(self.squad_id + 1)
        clean.assert_not_called()
        with self.assertRaises(NotFound):
            article_images.remove_image(self.squad_id + 1)
        with self.assertRaises(NotFound):
            article_images.article_image(uuid4())

    def test_listen_laden_keine_bilder(self) -> None:
        self._set(self.squad_id)

        with self.assertNumQueries(3) as queries:
            articles.all_articles()
            articles.articles_of("Menschen")
            articles.banner_ids()

        self.assertNotIn('"image"', " ".join(query["sql"] for query in queries.captured_queries))


class ArticleImageConnectionTests(TransactionTestCase):
    """Ausserhalb einer Transaktion, wie im Betrieb."""

    def test_beim_neukodieren_ist_keine_verbindung_belegt(self) -> None:
        article_id: int = articles.create_article("faction", "Menschen", "", "")["id"]
        held: list[bool] = []

        def clean(data: bytes, _encoded_bytes_max: int) -> bytes:
            held.append(connection.connection is not None)
            return data

        with mock.patch(CLEAN_PNG, side_effect=clean):
            article_images.set_image(article_id, b"png")

        self.assertEqual(held, [False])
