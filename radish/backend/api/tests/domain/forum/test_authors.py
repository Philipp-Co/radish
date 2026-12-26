from django.db.models import ProtectedError
from django.test import TestCase

from api.domain.forum.authors import AuthorIdentity, saved_author
from api.models.forum import Author, Thread, Topic


class AuthorTests(TestCase):
    """Eine Zeile je Benutzer, mit seinem aktuellen Namen."""

    def test_neuer_name_gilt_auch_fuer_alte_beitraege(self) -> None:
        topic: Topic = Topic.objects.create(name="Strategie", description="Wie man gewinnt.")
        thread: Thread = Thread.objects.create(
            topic=topic, author=saved_author(AuthorIdentity(7, "anna")), title="T", description="D", content="C"
        )

        saved_author(AuthorIdentity(7, "anna-neu"))
        saved_author(AuthorIdentity(8, "bert"))

        thread.refresh_from_db()
        self.assertEqual(thread.author.name, "anna-neu")
        self.assertEqual(list(Author.objects.order_by("id").values_list("id", "name")), [(7, "anna-neu"), (8, "bert")])

    def test_autor_mit_beitraegen_laesst_sich_nicht_loeschen(self) -> None:
        topic: Topic = Topic.objects.create(name="Strategie", description="Wie man gewinnt.")
        author: Author = saved_author(AuthorIdentity(7, "anna"))
        Thread.objects.create(topic=topic, author=author, title="T", description="D", content="C")

        with self.assertRaises(ProtectedError):
            author.delete()
