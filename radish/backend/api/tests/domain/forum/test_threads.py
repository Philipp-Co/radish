from django.test import TestCase

from api.domain.errors import Conflict, Forbidden, NotFound
from api.domain.forum import threads, topics
from api.domain.forum.authors import AuthorIdentity
from api.domain.forum.threads import ThreadDocument, ThreadPageDocument
from api.models.forum import Author, Post, Thread

ANNA: AuthorIdentity = AuthorIdentity(7, "anna")
BERT: AuthorIdentity = AuthorIdentity(8, "bert")


class ThreadTests(TestCase):
    """Die Ablaeufe der Threads: Auflisten, Anlegen, Aendern, Schliessen, Loeschen."""

    def setUp(self) -> None:
        self.topic_id: int = topics.create_topic("Strategie", "Wie man gewinnt.")["id"]

    def _create(self, title: str = "Erster Zug", identity: AuthorIdentity = ANNA) -> ThreadDocument:
        return threads.create_thread(self.topic_id, identity, title, "Worum es geht.", "Der Text.")

    def _titles(self, closed: bool, number: str | None = None) -> list[str]:
        page: ThreadPageDocument = threads.threads_page(self.topic_id, ANNA.id, closed, number)
        return [thread["title"] for thread in page["threads"]]

    def test_neuer_thread_ist_offen_und_kennt_seinen_autor(self) -> None:
        thread: ThreadDocument = self._create()

        self.assertEqual(
            thread,
            {
                "id": thread["id"],
                "topic_id": self.topic_id,
                "title": "Erster Zug",
                "description": "Worum es geht.",
                "content": "Der Text.",
                "author_name": "anna",
                "is_author": True,
                "is_closed": False,
                "created_at": thread["created_at"],
                "updated_at": None,
                "post_count": 0,
            },
        )
        self.assertFalse(threads.thread_document(thread["id"], BERT.id)["is_author"])

    def test_liste_trennt_offene_und_geschlossene_der_neueste_zuerst(self) -> None:
        self._create("A")
        closed: ThreadDocument = self._create("B")
        answered: ThreadDocument = self._create("C", BERT)
        threads.set_thread_closed(closed["id"], ANNA.id, True)
        text: str
        for text in ("Ja.", "Nein."):
            Post.objects.create(thread_id=answered["id"], author_id=BERT.id, content=text)

        page: ThreadPageDocument = threads.threads_page(self.topic_id, ANNA.id, False, None)

        self.assertEqual(
            [(thread["title"], thread["is_author"], thread["post_count"]) for thread in page["threads"]],
            [("C", False, 2), ("A", True, 0)],
        )
        self.assertNotIn("content", page["threads"][0])
        self.assertEqual(self._titles(closed=True), ["B"])

    def test_eine_seite_hat_hoechstens_20_threads(self) -> None:
        titles: list[str] = [self._create(str(number))["title"] for number in range(21)]

        self.assertEqual(self._titles(closed=False), titles[:0:-1])
        self.assertEqual(self._titles(closed=False, number="2"), titles[:1])
        self.assertEqual(threads.threads_page(self.topic_id, ANNA.id, False, None)["count"], 21)

    def test_neueste_sind_die_drei_juengsten_offenen_aus_allen_topics(self) -> None:
        self.assertEqual(threads.newest_threads(ANNA.id), {"threads": []})
        other_topic_id: int = topics.create_topic("Armeen", "Was man aufstellt.")["id"]
        self._create("A")
        self._create("B")
        answered: ThreadDocument = threads.create_thread(other_topic_id, BERT, "C", "Worum es geht.", "Der Text.")
        Post.objects.create(thread_id=answered["id"], author_id=BERT.id, content="Ja.")
        threads.set_thread_closed(self._create("D")["id"], ANNA.id, True)
        self._create("E")

        newest: list[ThreadDocument] = threads.newest_threads(ANNA.id)["threads"]

        self.assertEqual(
            [(thread["title"], thread["topic_id"], thread["is_author"], thread["post_count"]) for thread in newest],
            [("E", self.topic_id, True, 0), ("C", other_topic_id, False, 1), ("B", self.topic_id, True, 0)],
        )

    def test_autor_aendert_die_texte(self) -> None:
        thread: ThreadDocument = self._create()

        changed: ThreadDocument = threads.update_own_thread(thread["id"], ANNA.id, "Neu", "Kurz.", "Lang.")

        self.assertIsNotNone(changed["updated_at"])
        self.assertEqual(
            changed,
            {
                **thread,
                "title": "Neu",
                "description": "Kurz.",
                "content": "Lang.",
                "updated_at": changed["updated_at"],
            },
        )

    def test_geschlossenen_thread_aendert_und_loescht_der_autor_erst_nach_dem_oeffnen(self) -> None:
        thread: ThreadDocument = self._create()
        closed: ThreadDocument = threads.set_thread_closed(thread["id"], ANNA.id, True)

        with self.assertRaises(Conflict):
            threads.update_own_thread(thread["id"], ANNA.id, "Neu", "Kurz.", "Lang.")
        with self.assertRaises(Conflict):
            threads.delete_own_thread(thread["id"], ANNA.id)

        # Schliessen zaehlt nicht als Aenderung: updated_at bleibt leer.
        self.assertEqual(closed, {**thread, "is_closed": True})
        self.assertEqual(threads.set_thread_closed(thread["id"], ANNA.id, False), thread)
        self.assertEqual(threads.update_own_thread(thread["id"], ANNA.id, "Neu", "Kurz.", "Lang.")["title"], "Neu")

    def test_fremde_threads_schliesst_und_loescht_nur_ein_admin(self) -> None:
        thread: ThreadDocument = self._create()
        Post.objects.create(thread_id=thread["id"], author_id=ANNA.id, content="Ja.")

        with self.assertRaises(Forbidden):
            threads.update_own_thread(thread["id"], BERT.id, "Neu", "Kurz.", "Lang.")
        with self.assertRaises(Forbidden):
            threads.delete_own_thread(thread["id"], BERT.id)
        self.assertEqual(threads.thread_document(thread["id"], ANNA.id), {**thread, "post_count": 1})

        self.assertTrue(threads.set_thread_closed(thread["id"], BERT.id, True)["is_closed"])
        threads.delete_thread(thread["id"])
        self.assertFalse(Thread.objects.exists())
        self.assertFalse(Post.objects.exists())

    def test_verschobener_thread_behaelt_alles_ausser_dem_topic(self) -> None:
        thread: ThreadDocument = self._create()
        self._create("Bleibt")
        Post.objects.create(thread_id=thread["id"], author_id=ANNA.id, content="Ja.")
        threads.set_thread_closed(thread["id"], BERT.id, True)
        target_id: int = topics.create_topic("Armeen", "Was man aufstellt.")["id"]

        moved: ThreadDocument = threads.move_thread(thread["id"], ANNA.id, target_id)

        self.assertEqual(moved, {**thread, "topic_id": target_id, "is_closed": True, "post_count": 1})
        self.assertEqual(self._titles(closed=True), [])
        self.assertEqual(self._titles(closed=False), ["Bleibt"])
        self.assertEqual(threads.threads_page(target_id, ANNA.id, True, None)["count"], 1)
        self.assertEqual(threads.move_thread(thread["id"], ANNA.id, target_id), moved)
        with self.assertRaises(NotFound):
            threads.move_thread(thread["id"], ANNA.id, target_id + 1)
        self.assertEqual(threads.thread_document(thread["id"], ANNA.id), moved)

    def test_autor_loescht_nur_den_genannten_thread(self) -> None:
        self._create("Bleibt")
        threads.delete_own_thread(self._create("Weg")["id"], ANNA.id)

        self.assertEqual(self._titles(closed=False), ["Bleibt"])

    def test_unbekanntes_ist_nicht_gefunden(self) -> None:
        with self.assertRaises(NotFound):
            threads.threads_page(self.topic_id + 1, ANNA.id, False, None)
        with self.assertRaises(NotFound):
            threads.create_thread(self.topic_id + 1, ANNA, "T", "D", "C")
        with self.assertRaises(NotFound):
            threads.thread_document(1, ANNA.id)
        with self.assertRaises(NotFound):
            threads.set_thread_closed(1, ANNA.id, True)
        with self.assertRaises(NotFound):
            threads.move_thread(1, ANNA.id, self.topic_id)
        with self.assertRaises(NotFound):
            threads.delete_own_thread(1, ANNA.id)

        # Der gescheiterte Versuch hinterlaesst auch keinen Autor.
        self.assertFalse(Author.objects.exists())
