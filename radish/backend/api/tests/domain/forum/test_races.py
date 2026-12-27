import threading
import time
from collections.abc import Callable
from unittest import mock

from django.db import connection, transaction
from django.test import TransactionTestCase
from PIL import Image

from api.domain.errors import Conflict, NotFound
from api.domain.forum import attachments, posts, threads, topics
from api.domain.forum.authors import AuthorIdentity
from api.models.forum import Attachment, Post, Thread
from api.tests.domain.forum.image_helpers import saved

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

    def _attach(self, post_id: int) -> None:
        attachments.add_own_attachment(post_id, ANNA.id, saved(Image.new("L", (1, 1))))

    def test_admin_loescht_einen_post_mit_gerade_hochgeladenem_anhang(self) -> None:
        post_id: int = posts.create_post(self._create_thread(), ANNA, "Mit Bild.")["id"]

        self._run_while(lambda: self._attach(post_id), lambda: posts.delete_post(post_id))

        self.assertFalse(Post.objects.exists())
        self.assertFalse(Attachment.objects.exists())

    def test_anhang_an_einen_post_der_gerade_verschwindet(self) -> None:
        post_id: int = posts.create_post(self._create_thread(), ANNA, "Gleich weg.")["id"]

        with self.assertRaises(NotFound):
            self._run_while(lambda: posts.delete_post(post_id), lambda: self._attach(post_id))

        self.assertFalse(Attachment.objects.exists())

    def test_zwei_uploads_auf_den_letzten_platz(self) -> None:
        post_id: int = posts.create_post(self._create_thread(), ANNA, "Fast voll.")["id"]
        for _ in range(4):
            self._attach(post_id)

        with self.assertRaises(Conflict):
            self._run_while(lambda: self._attach(post_id), lambda: self._attach(post_id))

        self.assertEqual(Attachment.objects.count(), 5)

    def test_beim_neukodieren_ist_keine_verbindung_belegt(self) -> None:
        post_id: int = posts.create_post(self._create_thread(), ANNA, "Mit Bild.")["id"]
        held: list[bool] = []

        def clean(data: bytes) -> bytes:
            held.append(connection.connection is not None)
            return data

        with mock.patch("api.domain.forum.attachments.clean_png", side_effect=clean):
            self._attach(post_id)

        self.assertEqual(held, [False])
        self.assertEqual(Attachment.objects.count(), 1)
