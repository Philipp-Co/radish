from datetime import datetime, timedelta
from unittest import mock

from django.test import TestCase
from django.utils import timezone

from api.domain.errors import NotFound
from api.news.domain import entries
from api.news.models import NewsEntry


NOW: datetime = timezone.now()


class NewsEntryTests(TestCase):
    """Die Ablaeufe der News: Planen, Blaettern, Ersetzen, Loeschen."""

    def test_eine_seite_hat_hoechstens_20_eintraege_der_neueste_zuerst(self) -> None:
        created: list[NewsEntry] = [entries.create_entry(f"Patch {number}", "Neues.", NOW) for number in range(21)]

        self.assertEqual(list(entries.published_page(None)), created[:0:-1])
        self.assertEqual(list(entries.published_page("2")), [created[0]])

    def test_geplanter_eintrag_erscheint_erst_zu_seinem_zeitpunkt(self) -> None:
        planned_for: datetime = NOW + timedelta(days=1)
        planned: NewsEntry = entries.create_entry("Patch 2", "Neue Einheit.", planned_for)
        published: NewsEntry = entries.create_entry("Patch 1", "Neue Karte.", NOW)

        self.assertEqual(list(entries.published_page(None)), [published])
        self.assertEqual(entries.published_page(None).paginator.count, 1)
        self.assertEqual(list(entries.all_page(None)), [planned, published])
        with mock.patch("django.utils.timezone.now", return_value=planned_for):
            self.assertEqual(list(entries.published_page(None)), [planned, published])

    def test_aendern_ersetzt_alles_ausser_dem_zeitpunkt_des_erstellens(self) -> None:
        entry: NewsEntry = entries.create_entry("Patch 1", "Neue Karte.", NOW)
        created_at: datetime = entry.created_at
        yesterday: datetime = NOW - timedelta(days=1)

        entries.update_entry(entry.id, "Patch 1.1", "Neue Karte.\nNeue Einheit.", yesterday)

        self.assertEqual(
            [entries.entry_document(stored) for stored in entries.published_page(None)],
            [{
                "id": entry.id,
                "title": "Patch 1.1",
                "text": "Neue Karte.\nNeue Einheit.",
                "published_at": yesterday,
            }],
        )
        self.assertEqual(NewsEntry.objects.get().created_at, created_at)

    def test_loeschen_entfernt_nur_den_genannten_eintrag(self) -> None:
        kept: NewsEntry = entries.create_entry("Patch 1", "Neue Karte.", NOW)
        deleted: NewsEntry = entries.create_entry("Patch 2", "Neue Einheit.", NOW)

        entries.delete_entry(deleted.id)

        self.assertEqual(list(entries.published_page(None)), [kept])

    def test_unbekannter_eintrag_ist_nicht_gefunden(self) -> None:
        with self.assertRaises(NotFound):
            entries.update_entry(1, "Patch 1", "Neue Karte.", NOW)
        with self.assertRaises(NotFound):
            entries.delete_entry(1)

        self.assertFalse(NewsEntry.objects.exists())
