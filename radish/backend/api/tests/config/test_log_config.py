"""
Tests fuer das Log des Backends (config/log_config.py) und die Correlation-Id
aus django_guid (DJANGO_GUID in config/settings.py).
"""

import logging
import os
import re
from unittest import mock

from django.test import SimpleTestCase
from django_guid import clear_guid, set_guid
from django_guid.log_filters import CorrelationId

from config.log_config import (
    LOG_FORMAT,
    RadishFormatter,
    build_logging_config,
    log_level_from_environment,
    warn_unknown_log_level,
)
from web.tests.helpers import TestResponse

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
        line: str = format_line("api.domain.servers.instance_client", logging.WARNING, "Abbruch fehlgeschlagen")
        self.assertRegex(
            line,
            rf"^\[{TIMESTAMP}\]\[WARNING\]\[-\]\[backend\]\[api\.domain\.servers\.instance_client\]: "
            r"Abbruch fehlgeschlagen$",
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
        self.assertIn(f"][{CORRELATION_ID}][backend][", format_line("x", logging.INFO, "t"))

    def test_kind_logger_haengt_am_namen(self) -> None:
        name: str = logging.getLogger("api.domain").getChild("games").name
        self.assertIn("][api.domain.games]: ", format_line(name, logging.INFO, "t"))


class LogLevelTests(SimpleTestCase):
    def test_ohne_variable_gilt_info(self) -> None:
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(log_level_from_environment(), "INFO")

    def test_stufe_gross_oder_klein(self) -> None:
        with mock.patch.dict(os.environ, {"RADISH_LOG_LEVEL": "debug"}):
            self.assertEqual(log_level_from_environment(), "DEBUG")
        with mock.patch.dict(os.environ, {"RADISH_LOG_LEVEL": "Error"}):
            self.assertEqual(log_level_from_environment(), "ERROR")

    @mock.patch("config.log_config._logger")
    def test_unbekannte_stufe_gilt_info_und_wird_gemeldet(self, logger: mock.MagicMock) -> None:
        with mock.patch.dict(os.environ, {"RADISH_LOG_LEVEL": "Debugg"}):
            self.assertEqual(log_level_from_environment(), "INFO")
            warn_unknown_log_level()
        logger.warning.assert_called_once()
        self.assertIn("Debugg", logger.warning.call_args.args)

    @mock.patch("config.log_config._logger")
    def test_bekannte_stufe_wird_nicht_gemeldet(self, logger: mock.MagicMock) -> None:
        with mock.patch.dict(os.environ, {"RADISH_LOG_LEVEL": "warning"}):
            warn_unknown_log_level()
        logger.warning.assert_not_called()

    def test_critical_gilt_nicht(self) -> None:
        with mock.patch.dict(os.environ, {"RADISH_LOG_LEVEL": "critical"}):
            self.assertEqual(log_level_from_environment(), "INFO")

    def test_stufe_steht_am_root_logger(self) -> None:
        config: dict[str, object] = build_logging_config("WARNING")
        self.assertEqual(config["root"], {"level": "WARNING", "handlers": ["stdout"]})


class CorrelationIdTests(SimpleTestCase):
    """Die Middleware an einer Seite ohne Anmeldung und ohne Datenbank (/config.json)."""

    def tearDown(self) -> None:
        clear_guid()

    def test_id_aus_dem_header_kommt_zurueck(self) -> None:
        response: TestResponse = self.client.get("/config.json", HTTP_X_CORRELATION_ID=CORRELATION_ID)
        self.assertEqual(response["X-Correlation-Id"], CORRELATION_ID)

    def test_ohne_header_wird_eine_id_erzeugt(self) -> None:
        response: TestResponse = self.client.get("/config.json")
        self.assertRegex(response["X-Correlation-Id"], HEX_32)

    def test_ungueltige_id_wird_ersetzt_und_gemeldet(self) -> None:
        response: TestResponse
        with self.assertLogs("django_guid", logging.WARNING):
            response = self.client.get("/config.json", HTTP_X_CORRELATION_ID="kaputt")
        self.assertRegex(response["X-Correlation-Id"], HEX_32)
