from uuid import uuid4

from django.db import IntegrityError, transaction
from django.test import TestCase

from api.domain.errors import Conflict, DomainError, Invalid, NotFound
from api.domain.fraktionen import articles
from api.domain.fraktionen.articles import ArticleDocument
from api.models.fraktionen import Article


class ArticleTests(TestCase):
    """Artikel zu Fraktionen und ihrem Arsenal, zugeordnet allein ueber die eingetragenen Namen."""

    def setUp(self) -> None:
        self.faction: ArticleDocument = articles.create_article("faction", "Menschen", "", "Die Menschen.")
        self.squad: ArticleDocument = articles.create_article("unit", "Menschen", "Trupp", "")

    def assert_field_error(self, expected: type[DomainError], field: str, *values: str) -> None:
        """Prueft, dass sich ein Artikel mit diesen Werten nicht anlegen laesst und an welchem Feld es liegt."""
        with self.assertRaises(expected) as raised:
            articles.create_article(*values)
        self.assertEqual(raised.exception.field, field)

    def test_artikel_einer_fraktion(self) -> None:
        articles.create_article("unit", "Fremde", "Trupp", "Andere Fraktion, gleicher Name.")

        self.assertCountEqual(articles.articles_of("Menschen"), [self.faction, self.squad])
        self.assertEqual(articles.articles_of("menschen"), [])
        self.assertEqual([entry["faction"] for entry in articles.all_articles()], ["Fremde", "Menschen", "Menschen"])
        self.assertEqual(articles.banner_ids(), {"Menschen": None})

    def test_je_art_und_name_nur_ein_artikel(self) -> None:
        self.assert_field_error(Conflict, "faction", "faction", "Menschen", "", "Noch einer.")
        self.assert_field_error(Conflict, "name", "unit", "Menschen", "Trupp", "Noch einer.")

        weapon: ArticleDocument = articles.create_article("weapon", "Menschen", "Trupp", "Andere Art, gleicher Name.")
        with self.assertRaises(Conflict):
            articles.update_article(weapon["id"], "unit", "Menschen", "Trupp", "")
        self.assertEqual(articles.article(weapon["id"]), weapon)

    def test_name_nur_im_arsenal(self) -> None:
        self.assert_field_error(Invalid, "name", "faction", "Fremde", "Trupp", "")
        self.assert_field_error(Invalid, "name", "unit", "Menschen", "", "")

    def test_laenge_des_textes_haengt_an_der_art(self) -> None:
        articles.update_article(self.faction["id"], "faction", "Menschen", "", "x" * 8192)
        articles.update_article(self.squad["id"], "unit", "Menschen", "Trupp", "x" * 2048)

        self.assert_field_error(Invalid, "text", "faction", "Fremde", "", "x" * 8193)
        kind: str
        for kind in ("unit", "weapon", "equipment"):
            with self.subTest(kind=kind):
                self.assert_field_error(Invalid, "text", kind, "Fremde", "Trupp", "x" * 2049)

    def test_aendern_und_loeschen(self) -> None:
        changed: ArticleDocument = articles.update_article(self.squad["id"], "unit", "Menschen", "Zug", "Neu.")

        self.assertEqual((changed["name"], changed["text"]), ("Zug", "Neu."))
        self.assertEqual(articles.article(self.squad["id"]), changed)
        articles.delete_article(self.squad["id"])
        self.assertEqual(articles.all_articles(), [self.faction])

    def test_unbekanntes_ist_nicht_gefunden(self) -> None:
        unknown: int = self.squad["id"] + 1
        with self.assertRaises(NotFound):
            articles.update_article(unknown, "unit", "Menschen", "Zug", "")
        with self.assertRaises(NotFound):
            articles.delete_article(unknown)

    def test_die_datenbank_haelt_name_und_bild_stimmig(self) -> None:
        broken: Article
        for broken in (
            Article(kind="faction", faction="Fremde", name="Trupp"),
            Article(kind="unit", faction="Fremde"),
            Article(kind="faction", faction="Fremde", image_id=uuid4()),
            Article(kind="faction", faction="Fremde", image=b"png"),
        ):
            with self.subTest(article=str(broken)), self.assertRaises(IntegrityError), transaction.atomic():
                broken.save()
