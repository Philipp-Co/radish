"""
Tests fuer das Log des game-servers (config/log_config.py) und die
Correlation-Id aus django_guid (DJANGO_GUID in config/settings.py).
"""

# Den Mock-Parameter setzt der @mock.patch-Dekorator der Klasse in jeden
# Test ein, auch dort, wo der Test ihn nicht braucht.
# pylint: disable=unused-argument

import logging
import os
import re
from unittest import mock

from django.test import SimpleTestCase
from django.urls import reverse
from django_guid import clear_guid, get_guid, set_guid
from django_guid.log_filters import CorrelationId
from rest_framework.test import APISimpleTestCase

from config.log_config import (
    LOG_FORMAT,
    RadishFormatter,
    build_logging_config,
    log_level_from_environment,
    warn_unknown_log_level,
)
from instances.tests.helpers import TestResponse, authenticate_as_backend

CORRELATION_ID: str = "3f2a9c0e5b7d41e800000000000002a1"
HEX_32: re.Pattern[str] = re.compile(r"^[0-9a-f]{32}$")
TIMESTAMP: str = r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z"


def format_line(name: str, level: int, message: str) -> str:
    """Eine Zeile, wie der Handler aus LOGGING sie schreibt: Filter, dann Formatter."""
    record: logging.LogRecord = logging.LogRecord(name, level, __file__, 1, message, None, None)
    CorrelationId().filter(record)
    return RadishFormatter(LOG_FORMAT).format(record)


class LogLineTests(SimpleTestCase):
    def tearDown(self) -> None:
        clear_guid()

    def test_zeile_hat_kopf_und_text(self) -> None:
        line: str = format_line("instances.domain.game_files", logging.WARNING, "Abbruch nicht vollstaendig")
        self.assertRegex(
            line,
            rf"^\[{TIMESTAMP}\]\[WARNING\]\[-\]\[game-server\]\[instances\.domain\.game_files\]: "
            r"Abbruch nicht vollstaendig$",
        )

    def test_stufe_wird_auf_sieben_zeichen_aufgefuellt(self) -> None:
        self.assertIn("][INFO   ][", format_line("x", logging.INFO, "t"))
        self.assertIn("][DEBUG  ][", format_line("x", logging.DEBUG, "t"))
        self.assertIn("][ERROR  ][", format_line("x", logging.ERROR, "t"))

    def test_zeit_steht_in_utc(self) -> None:
        record: logging.LogRecord = logging.LogRecord("x", logging.INFO, __file__, 1, "t", None, None)
        record.created = 0.25
        record.msecs = 250.0
        self.assertEqual(RadishFormatter(LOG_FORMAT).formatTime(record), "1970-01-01T00:00:00.250Z")

    def test_correlation_id_aus_django_guid_steht_im_feld(self) -> None:
        set_guid(CORRELATION_ID)
        self.assertIn(f"][{CORRELATION_ID}][game-server][", format_line("x", logging.INFO, "t"))

    def test_kind_logger_haengt_am_namen(self) -> None:
        name: str = logging.getLogger("instances.domain").getChild("whitelist").name
        self.assertIn("][instances.domain.whitelist]: ", format_line(name, logging.INFO, "t"))


class LogLevelTests(SimpleTestCase):
    def test_ohne_variable_gilt_info(self) -> None:
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(log_level_from_environment(), "INFO")

    def test_stufe_gross_oder_klein(self) -> None:
        with mock.patch.dict(os.environ, {"RADISH_LOG_LEVEL": "debug"}):
            self.assertEqual(log_level_from_environment(), "DEBUG")
        with mock.patch.dict(os.environ, {"RADISH_LOG_LEVEL": "Error"}):
            self.assertEqual(log_level_from_environment(), "ERROR")

    def test_unbekannte_stufe_gilt_info_und_wird_gemeldet(self) -> None:
        with mock.patch.dict(os.environ, {"RADISH_LOG_LEVEL": "Debugg"}):
            self.assertEqual(log_level_from_environment(), "INFO")
            with self.assertLogs("config.log_config", logging.WARNING) as logs:
                warn_unknown_log_level()
        self.assertIn("Unbekannte Stufe 'Debugg'", logs.output[0])

    def test_bekannte_stufe_wird_nicht_gemeldet(self) -> None:
        with mock.patch.dict(os.environ, {"RADISH_LOG_LEVEL": "warning"}):
            with self.assertNoLogs("config.log_config"):
                warn_unknown_log_level()

    def test_critical_gilt_nicht(self) -> None:
        with mock.patch.dict(os.environ, {"RADISH_LOG_LEVEL": "critical"}):
            self.assertEqual(log_level_from_environment(), "INFO")

    def test_stufe_steht_am_root_logger(self) -> None:
        config: dict[str, object] = build_logging_config("WARNING")
        self.assertEqual(config["root"], {"level": "WARNING", "handlers": ["stdout"]})


@mock.patch("instances.interfaces.game_cancel_view.cancel_game")
class CorrelationIdTests(APISimpleTestCase):
    def setUp(self) -> None:
        self.url: str = reverse("instances:game-cancel", args=["game-instance-1"])
        authenticate_as_backend(self)

    def tearDown(self) -> None:
        clear_guid()

    def test_id_aus_dem_header_gilt_in_der_anfrage_und_kommt_zurueck(self, cancel_game: mock.MagicMock) -> None:
        seen: list[str | None] = []
        cancel_game.side_effect = lambda name: seen.append(get_guid())
        response: TestResponse = self.client.post(self.url, HTTP_X_CORRELATION_ID=CORRELATION_ID)
        self.assertEqual(seen, [CORRELATION_ID])
        self.assertEqual(response["X-Correlation-Id"], CORRELATION_ID)

    def test_ohne_header_wird_eine_id_erzeugt(self, cancel_game: mock.MagicMock) -> None:
        response: TestResponse = self.client.post(self.url)
        self.assertRegex(response["X-Correlation-Id"], HEX_32)

    def test_ungueltige_id_wird_ersetzt_und_gemeldet(self, cancel_game: mock.MagicMock) -> None:
        with self.assertLogs("django_guid", logging.WARNING):
            response: TestResponse = self.client.post(self.url, HTTP_X_CORRELATION_ID="kaputt")
        self.assertRegex(response["X-Correlation-Id"], HEX_32)
