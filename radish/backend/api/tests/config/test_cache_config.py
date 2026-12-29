import os
from collections.abc import Callable
from datetime import time
from unittest import mock
from zoneinfo import ZoneInfo

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase

from config import cache_config

RULES: str = "RADISH_CACHE_FORUM_RULES_SECONDS"
RESET_TIME: str = "RADISH_CACHE_NEWS_RESET_TIME"
TIME_ZONE: str = "RADISH_CACHE_TIME_ZONE"


class CacheConfigTests(SimpleTestCase):
    """Die Dauern des Caches kommen aus der Umgebung, sonst aus DEFAULTS."""

    def test_ohne_oder_mit_leeren_variablen_gelten_die_defaults(self) -> None:
        environment: dict[str, str]
        for environment in ({}, dict.fromkeys(cache_config.DEFAULTS, "")):
            with self.subTest(environment=environment), mock.patch.dict(os.environ, environment, clear=True):
                self.assertEqual(cache_config.seconds(RULES), 2_592_000)
                self.assertEqual(cache_config.time_of_day(RESET_TIME), time(0, 0))
                self.assertEqual(cache_config.time_zone(TIME_ZONE), ZoneInfo("Europe/Berlin"))

    def test_werte_aus_der_umgebung_gehen_vor(self) -> None:
        with mock.patch.dict(os.environ, {RULES: "0", RESET_TIME: "06:30", TIME_ZONE: "UTC"}):
            self.assertEqual(cache_config.seconds(RULES), 0)
            self.assertEqual(cache_config.time_of_day(RESET_TIME), time(6, 30))
            self.assertEqual(cache_config.time_zone(TIME_ZONE), ZoneInfo("UTC"))

    def test_ungueltige_werte_nennen_die_variable(self) -> None:
        name: str
        value: str
        read: Callable[[str], object]
        for name, value, read in (
            (RULES, "-1", cache_config.seconds),
            (RULES, "ein Tag", cache_config.seconds),
            (RESET_TIME, "24:00", cache_config.time_of_day),
            (TIME_ZONE, "Europe/Radish", cache_config.time_zone),
            (TIME_ZONE, "Europe", cache_config.time_zone),
            (TIME_ZONE, "../UTC", cache_config.time_zone),
        ):
            with self.subTest(value=value), mock.patch.dict(os.environ, {name: value}):
                with self.assertRaisesRegex(ImproperlyConfigured, name):
                    read(name)
