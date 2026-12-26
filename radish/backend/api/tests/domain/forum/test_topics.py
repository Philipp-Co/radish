from django.test import TestCase

from api.domain.errors import Conflict, NotFound
from api.domain.forum import topics
from api.domain.forum.topics import TopicDocument
from api.models.forum import Author, Post, Thread, Topic


class TopicTests(TestCase):
    """Die Ablaeufe der Topics: Lesen, Anlegen, Ersetzen, Loeschen."""

    def setUp(self) -> None:
        self.author: Author = Author.objects.create(id=7, name="anna")

    def _add_thread(self, topic_id: int, is_closed: bool = False) -> Thread:
        return Thread.objects.create(
            topic_id=topic_id, author=self.author, title="T", description="D", content="C", is_closed=is_closed
        )

    def test_topics_stehen_nach_namen_und_zaehlen_nur_offene_threads(self) -> None:
        strategy: TopicDocument = topics.create_topic("Strategie", "Wie man gewinnt.")
        armies: TopicDocument = topics.create_topic("Armeen", "Was man aufstellt.")
        self._add_thread(strategy["id"])
        self._add_thread(strategy["id"])
        self._add_thread(strategy["id"], is_closed=True)

        self.assertEqual(topics.all_topics(), [armies, {**strategy, "open_thread_count": 2}])
        self.assertEqual(armies["open_thread_count"], 0)

    def test_aendern_ersetzt_name_und_beschreibung(self) -> None:
        topic: TopicDocument = topics.create_topic("Strategie", "Wie man gewinnt.")
        self._add_thread(topic["id"])

        changed: TopicDocument = topics.update_topic(topic["id"], "Taktik", "Zug um Zug.")

        self.assertEqual(
            changed, {"id": topic["id"], "name": "Taktik", "description": "Zug um Zug.", "open_thread_count": 1}
        )
        self.assertEqual(topics.topic_document(topic["id"]), changed)

    def test_vergebener_name_ist_ein_konflikt_am_feld(self) -> None:
        topics.create_topic("Strategie", "Wie man gewinnt.")
        other: TopicDocument = topics.create_topic("Armeen", "Was man aufstellt.")

        with self.assertRaises(Conflict) as created:
            topics.create_topic("Strategie", "Noch einmal.")
        with self.assertRaises(Conflict) as renamed:
            topics.update_topic(other["id"], "Strategie", "Noch einmal.")

        self.assertEqual([created.exception.field, renamed.exception.field], ["name", "name"])
        self.assertEqual(topics.topic_document(other["id"]), other)

    def test_loeschen_nimmt_threads_und_posts_mit_aber_nur_die_eigenen(self) -> None:
        deleted: TopicDocument = topics.create_topic("Strategie", "Wie man gewinnt.")
        kept: TopicDocument = topics.create_topic("Armeen", "Was man aufstellt.")
        Post.objects.create(thread=self._add_thread(deleted["id"]), author=self.author, content="Weg")
        kept_post: Post = Post.objects.create(
            thread=self._add_thread(kept["id"]), author=self.author, content="Bleibt"
        )

        topics.delete_topic(deleted["id"])

        self.assertEqual([topic["id"] for topic in topics.all_topics()], [kept["id"]])
        self.assertEqual(list(Post.objects.all()), [kept_post])
        self.assertTrue(Author.objects.filter(id=self.author.id).exists())

    def test_unbekanntes_topic_ist_nicht_gefunden(self) -> None:
        with self.assertRaises(NotFound):
            topics.topic_document(1)
        with self.assertRaises(NotFound):
            topics.update_topic(1, "Strategie", "Wie man gewinnt.")
        with self.assertRaises(NotFound):
            topics.delete_topic(1)

        self.assertFalse(Topic.objects.exists())
