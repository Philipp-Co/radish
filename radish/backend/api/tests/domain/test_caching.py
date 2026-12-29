import warnings
from unittest import mock

from django.core.cache import caches
from django.core.cache.backends.dummy import DummyCache
from django.db import transaction
from django.test import SimpleTestCase, TestCase, override_settings

from api.domain.caching import cached, invalidate
from api.domain.errors import NotFound
from config import cache_config


class PageCacheInTestsTests(SimpleTestCase):
    """Ohne Zutun laufen Tests ohne Cache (config/test_runner.py), auch mit --parallel."""

    def test_der_cache_ist_abgeschaltet(self) -> None:
        self.assertIsInstance(caches["pages"], DummyCache)


@override_settings(CACHES=cache_config.CACHES)
class CachingTests(TestCase):
    """Geladen wird nur, was fehlt, und nach einer Aenderung sieht niemand mehr den alten Stand."""

    def setUp(self) -> None:
        caches["pages"].clear()
        self.load: mock.Mock = mock.Mock(side_effect=["alt", "neu"])

    def read(self, area: str = "test", key: str = "liste", seconds: float = 60) -> str:
        """Liest ein Dokument, das self.load liefert."""
        return cached(area, key, self.load, lambda: seconds)

    def test_geladen_wird_nur_einmal(self) -> None:
        self.assertEqual([self.read(), self.read()], ["alt", "alt"])
        self.load.assert_called_once_with()

    def test_auch_none_wird_gespeichert(self) -> None:
        self.load.side_effect = [None, "neu"]

        self.assertEqual([self.read(), self.read()], [None, None])

    def test_null_sekunden_speichern_nicht(self) -> None:
        self.assertEqual([self.read(seconds=0), self.read(seconds=0)], ["alt", "neu"])

    def test_ein_fehler_wird_nicht_gespeichert(self) -> None:
        self.load.side_effect = [NotFound("Gibt es nicht."), "neu"]

        with self.assertRaises(NotFound):
            self.read()

        self.assertEqual(self.read(), "neu")

    def test_ein_name_mit_leerzeichen_und_umlauten_ist_ein_gueltiger_schluessel(self) -> None:
        name: str = "Käfer & Söhne " * 20

        with warnings.catch_warnings(action="error"):
            self.assertEqual([self.read(key=name), self.read(key=name)], ["alt", "alt"])

    def test_verworfen_wird_nur_der_eigene_bereich(self) -> None:
        self.assertEqual([self.read("eins"), self.read("zwei")], ["alt", "neu"])
        self.load.side_effect = ["neuer"]

        with self.captureOnCommitCallbacks(execute=True):
            invalidate("eins")

        self.assertEqual([self.read("eins"), self.read("zwei")], ["neuer", "neu"])

    def test_nach_einem_rollback_bleibt_der_eintrag(self) -> None:
        self.read()

        with self.captureOnCommitCallbacks(execute=True):
            with self.assertRaises(NotFound), transaction.atomic():
                invalidate("test")
                raise NotFound("Gibt es nicht.")

        self.assertEqual(self.read(), "alt")

    def test_wer_waehrend_des_verwerfens_laedt_hinterlaesst_nichts(self) -> None:
        """Ein Leser hat den alten Stand schon gelesen, legt ihn aber erst nach dem Verwerfen ab."""

        def load_while_other_saves() -> str:
            with self.captureOnCommitCallbacks(execute=True):
                invalidate("test")
            return "alt"

        self.assertEqual(cached("test", "liste", load_while_other_saves, lambda: 60), "alt")
        self.load.side_effect = ["neu"]

        self.assertEqual(self.read(), "neu")

    def test_die_dauer_wird_vor_dem_laden_bestimmt(self) -> None:
        calls: mock.Mock = mock.Mock()
        calls.seconds.return_value = 60
        calls.load.return_value = "neu"

        cached("test", "liste", calls.load, calls.seconds)

        self.assertEqual(calls.mock_calls, [mock.call.seconds(), mock.call.load()])
