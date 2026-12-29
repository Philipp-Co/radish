from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from unittest import mock

from api.domain.news import entries
from api.models.news import NewsEntry
from api.tests.page_cache_test_case import PageCacheTestCase

# 13:00 Uhr in Berlin. In der Vergangenheit, damit die Eintraege auch ohne at() veroeffentlicht sind.
NOON: datetime = datetime(2026, 1, 15, 12, 0, tzinfo=timezone.utc)
SECOND: timedelta = timedelta(seconds=1)


@contextmanager
def at(moment: datetime) -> Iterator[None]:
    """Stellt die Uhr fuer Django und seinen Cache auf diesen Zeitpunkt."""
    with (
        mock.patch("django.utils.timezone.now", return_value=moment),
        mock.patch("time.time", return_value=moment.timestamp()),
    ):
        yield


def titles_at(moment: datetime) -> list[str]:
    """Die Titel, die ein Leser zu diesem Zeitpunkt auf der ersten Seite sieht."""
    with at(moment):
        return [entry["title"] for entry in entries.published_document(None)["news"]]


class NewsCacheTests(PageCacheTestCase):
    """Die erste Seite kommt aus dem Cache, zeigt jede Aenderung sofort und geplante Eintraege puenktlich."""

    def setUp(self) -> None:
        super().setUp()
        self.entry_id: int = entries.create_entry("Alt", "Text", NOON - timedelta(days=30)).id

    def _add_unnoticed(self, title: str) -> None:
        """Speichert am Code vorbei: Zu sehen ist der Eintrag erst, wenn der Cache ablaeuft."""
        NewsEntry.objects.create(title=title, text="Text", published_at=NOON - timedelta(days=1))

    def test_die_erste_seite_kommt_aus_dem_cache_und_zeigt_jede_aenderung(self) -> None:
        self.assert_cached(lambda: [entries.published_document(None), entries.published_document("1")])

        change: Callable[[], object]
        for change in (
            lambda: entries.create_entry("Neu", "Text", NOON - timedelta(days=2)),
            lambda: entries.update_entry(self.entry_id, "Alt", "Anderer Text", NOON - timedelta(days=30)),
            lambda: entries.delete_entry(self.entry_id),
        ):
            self.assert_shows_change(lambda: entries.published_document(None), change)

    def test_andere_seiten_kommen_nie_in_den_cache(self) -> None:
        number: str
        for number in ("2", "5000", "abc", ""):
            with self.subTest(number=number):
                entries.published_document(number)
                with self.assertNumQueries(2):
                    entries.published_document(number)

    def test_ein_geplanter_eintrag_erscheint_puenktlich(self) -> None:
        planned: datetime = NOON + timedelta(hours=1)
        entries.create_entry("Geplant", "Text", planned)

        self.assertEqual(titles_at(NOON), ["Alt"])
        self.assertEqual(titles_at(planned - SECOND), ["Alt"])
        self.assertEqual(titles_at(planned), ["Geplant", "Alt"])

    def test_um_mitternacht_in_berlin_laeuft_die_seite_ab(self) -> None:
        """Ein Eintrag fuer uebermorgen haelt sie nicht laenger; an den Tagen der Zeitumstellung stimmt es auch."""
        entries.create_entry("Spaeter", "Text", datetime(2028, 1, 1, tzinfo=timezone.utc))
        start: datetime
        midnight: datetime
        for start, midnight in (
            (NOON, datetime(2026, 1, 15, 23, 0, tzinfo=timezone.utc)),
            # Genau um Mitternacht gilt schon die naechste.
            (datetime(2026, 1, 15, 23, 0, tzinfo=timezone.utc), datetime(2026, 1, 16, 23, 0, tzinfo=timezone.utc)),
            # Der 29. Maerz hat 23 Stunden, der 25. Oktober 25.
            (datetime(2026, 3, 28, 23, 30, tzinfo=timezone.utc), datetime(2026, 3, 29, 22, 0, tzinfo=timezone.utc)),
            (datetime(2026, 10, 24, 22, 30, tzinfo=timezone.utc), datetime(2026, 10, 25, 23, 0, tzinfo=timezone.utc)),
        ):
            with self.subTest(start=start):
                before: list[str] = titles_at(start)
                self._add_unnoticed(f"Unbemerkt {start}")

                self.assertEqual(titles_at(midnight - SECOND), before)
                self.assertEqual(len(titles_at(midnight)), len(before) + 1)
