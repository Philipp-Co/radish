import threading
import time
from collections.abc import Callable

from django.db import connection, transaction
from django.test import TransactionTestCase

from api.domain.errors import Conflict, NotFound
from api.domain.forum import posts, threads, topics
from api.domain.forum.authors import AuthorIdentity
from api.models.forum import Post, Thread

# So lange haelt der zweite Thread seine Sperren, siehe test_game_race.py.
HOLD_SECONDS: float = 0.5

ANNA: AuthorIdentity = AuthorIdentity(7, "anna")


class ForumRaceTests(TransactionTestCase):
    """
    Zwei Anfragen zugleich. Der zweite Thread spielt die erste und haelt deren
    Sperren HOLD_SECONDS lang; die eigentliche Anfrage muss so lange warten.
    """

    def setUp(self) -> None:
        self.topic_id: int = topics.create_topic("Strategie", "Wie man gewinnt.")["id"]

    def _run_while(self, first: Callable[[], object], second: Callable[[], object]) -> None:
        """Fuehrt second aus, waehrend first getan, aber noch nicht bestaetigt ist."""
        locked: threading.Event = threading.Event()

        def first_request() -> None:
            try:
                with transaction.atomic():
                    first()
                    locked.set()
                    time.sleep(HOLD_SECONDS)
            finally:
                connection.close()

        worker: threading.Thread = threading.Thread(target=first_request)
        worker.start()
        try:
            self.assertTrue(locked.wait(timeout=5))
            second()
        finally:
            worker.join()

    def _create_thread(self) -> int:
        return threads.create_thread(self.topic_id, ANNA, "T", "D", "C")["id"]

    def test_thread_in_einem_topic_das_gerade_verschwindet(self) -> None:
        with self.assertRaises(NotFound):
            self._run_while(lambda: topics.delete_topic(self.topic_id), self._create_thread)

        self.assertFalse(Thread.objects.exists())

    def test_topic_loeschen_nimmt_einen_gerade_angelegten_thread_mit(self) -> None:
        self._run_while(self._create_thread, lambda: topics.delete_topic(self.topic_id))

        self.assertEqual(topics.all_topics(), [])
        self.assertFalse(Thread.objects.exists())

    def test_post_in_einem_thread_der_gerade_geschlossen_wird(self) -> None:
        thread_id: int = self._create_thread()

        with self.assertRaises(Conflict):
            self._run_while(
                lambda: threads.set_thread_closed(thread_id, ANNA.id, True),
                lambda: posts.create_post(thread_id, ANNA, "Zu spaet."),
            )

        self.assertFalse(Post.objects.exists())

    def test_aendern_eines_posts_dessen_thread_gerade_geschlossen_wird(self) -> None:
        thread_id: int = self._create_thread()
        post_id: int = posts.create_post(thread_id, ANNA, "Vorher.")["id"]

        with self.assertRaises(Conflict):
            self._run_while(
                lambda: threads.set_thread_closed(thread_id, ANNA.id, True),
                lambda: posts.update_own_post(post_id, ANNA.id, "Zu spaet."),
            )

        self.assertEqual(Post.objects.get().content, "Vorher.")

    def test_loeschen_eines_posts_dessen_thread_gerade_geschlossen_wird(self) -> None:
        thread_id: int = self._create_thread()
        post_id: int = posts.create_post(thread_id, ANNA, "Bleibt.")["id"]

        with self.assertRaises(Conflict):
            self._run_while(
                lambda: threads.set_thread_closed(thread_id, ANNA.id, True),
                lambda: posts.delete_own_post(post_id, ANNA.id),
            )

        self.assertTrue(Post.objects.exists())

    def test_topic_loeschen_nimmt_einen_gerade_geschriebenen_post_mit(self) -> None:
        thread_id: int = self._create_thread()

        self._run_while(
            lambda: posts.create_post(thread_id, ANNA, "Gerade noch."), lambda: topics.delete_topic(self.topic_id)
        )

        self.assertFalse(Post.objects.exists())

    def test_post_in_einem_thread_dessen_topic_gerade_verschwindet(self) -> None:
        thread_id: int = self._create_thread()

        with self.assertRaises(NotFound):
            self._run_while(
                lambda: topics.delete_topic(self.topic_id), lambda: posts.create_post(thread_id, ANNA, "Zu spaet.")
            )

        self.assertFalse(Post.objects.exists())

    def test_verschieben_rettet_einen_thread_vor_dem_loeschen_seines_topics(self) -> None:
        thread_id: int = self._create_thread()
        target_id: int = topics.create_topic("Armeen", "Was man aufstellt.")["id"]

        self._run_while(
            lambda: threads.move_thread(thread_id, ANNA.id, target_id), lambda: topics.delete_topic(self.topic_id)
        )

        self.assertEqual(Thread.objects.get().topic_id, target_id)

    def test_verschieben_eines_threads_dessen_topic_gerade_verschwindet(self) -> None:
        thread_id: int = self._create_thread()
        target_id: int = topics.create_topic("Armeen", "Was man aufstellt.")["id"]

        with self.assertRaises(NotFound):
            self._run_while(
                lambda: topics.delete_topic(self.topic_id), lambda: threads.move_thread(thread_id, ANNA.id, target_id)
            )

        self.assertFalse(Thread.objects.exists())

    def test_verschieben_in_ein_topic_das_gerade_verschwindet(self) -> None:
        thread_id: int = self._create_thread()
        target_id: int = topics.create_topic("Armeen", "Was man aufstellt.")["id"]

        with self.assertRaises(NotFound):
            self._run_while(
                lambda: topics.delete_topic(target_id), lambda: threads.move_thread(thread_id, ANNA.id, target_id)
            )

        self.assertEqual(Thread.objects.get().topic_id, self.topic_id)
