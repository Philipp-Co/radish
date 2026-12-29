from collections.abc import Callable

from api.domain.forum import threads, topics
from api.domain.forum.authors import AuthorIdentity
from api.tests.page_cache_test_case import PageCacheTestCase

ANNA: AuthorIdentity = AuthorIdentity(7, "anna")


class TopicsCacheTests(PageCacheTestCase):
    """Die Liste der Topics kommt aus dem Cache; Namen und Zahl der offenen Threads stimmen trotzdem immer."""

    def setUp(self) -> None:
        super().setUp()
        self.topic_id: int = topics.create_topic("Strategie", "Wie man gewinnt.")["id"]

    def _new_thread(self) -> int:
        return threads.create_thread(self.topic_id, ANNA, "Erster Zug", "Worum es geht.", "Der Text.")["id"]

    def _assert_list_shows(self, *changes: Callable[[], object]) -> None:
        change: Callable[[], object]
        for change in changes:
            self.assert_shows_change(topics.all_topics, change)

    def test_die_liste_kommt_aus_dem_cache(self) -> None:
        self._new_thread()

        self.assert_cached(topics.all_topics)

    def test_aenderungen_an_topics_sind_sofort_zu_sehen(self) -> None:
        self._assert_list_shows(
            lambda: topics.create_topic("Armeen", "Was man aufstellt."),
            lambda: topics.update_topic(self.topic_id, "Taktik", "Zug um Zug."),
            lambda: topics.delete_topic(self.topic_id),
        )

    def test_die_zahl_offener_threads_stimmt_nach_jeder_aenderung(self) -> None:
        other_id: int = topics.create_topic("Armeen", "Was man aufstellt.")["id"]
        first: int = self._new_thread()
        second: int = self._new_thread()

        self._assert_list_shows(
            self._new_thread,
            lambda: threads.set_thread_closed(first, ANNA.id, True),
            lambda: threads.set_thread_closed(first, ANNA.id, False),
            lambda: threads.move_thread(first, ANNA.id, other_id),
            lambda: threads.delete_own_thread(first, ANNA.id),
            lambda: threads.delete_thread(second),
        )
