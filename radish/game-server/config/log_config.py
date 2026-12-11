"""
Das Log des game-servers, im selben Format wie das der C-Server im Container
(radish/logging/include/radish/logging/logging.h, docs/logging.md):

    [zeitstempel][loglevel][correlation-id][instanz][name]: text

Gebaut wird es aus dem logging-Paket von Python, nicht nachprogrammiert:
LOGGING ist ein dictConfig-Dict, das Django (settings.LOGGING) und gunicorn
(config/gunicorn_conf.py, logconfig_dict) gleichermassen anwenden. So laufen
die eigenen Logger (instances.*), Django, django_guid und gunicorn ueber
denselben Handler. Die Felder:

- zeitstempel: UTC, ISO 8601 mit Millisekunden und "Z" (RadishFormatter).
- loglevel: levelname, auf sieben Zeichen aufgefuellt.
- correlation-id: die der Anfrage, gesetzt von der Middleware django_guid
  (Header X-Correlation-Id, sonst neu erzeugt); ausserhalb einer Anfrage "-".
- instanz: fest "game-server" -- Django bedient alle Instanzen des Containers.
- name: der Name des Python-Loggers (logging.getLogger(__name__)), also etwa
  "instances.domain.game_files"; getChild() haengt daran wie gewohnt an.

Das Backend hat eine Kopie (radish/backend/config/log_config.py, Instanz
"backend"); wer hier etwas am Format aendert, aendert es dort mit.

Die Stufe kommt aus RADISH_LOG_LEVEL, wie bei den C-Servern im selben
Container: debug, info, warning oder error, gross oder klein. Fehlt sie oder
ist sie unbekannt, gilt INFO; eine unbekannte meldet warn_unknown_log_level().
"""

import logging
import os
import time

# Die Variable mit der Stufe, dieselbe wie die der C-Server (game-server-core/src/main.c).
LOG_LEVEL_VARIABLE: str = "RADISH_LOG_LEVEL"

# Die Stufen, die wie in radish/logging gelten. CRITICAL gibt es dort nicht.
LOG_LEVELS: tuple[str, ...] = ("DEBUG", "INFO", "WARNING", "ERROR")

# Was gilt, wenn RADISH_LOG_LEVEL fehlt oder unbekannt ist.
DEFAULT_LOG_LEVEL: str = "INFO"

# Steht im Feld instanz jeder Zeile.
INSTANCE: str = "game-server"

# Steht in einem leeren Feld, wie in radish/logging.
EMPTY_FIELD: str = "-"

LOG_FORMAT: str = f"[%(asctime)s][%(levelname)-7s][%(correlation_id)s][{INSTANCE}][%(name)s]: %(message)s"

_logger: logging.Logger = logging.getLogger(__name__)


class RadishFormatter(logging.Formatter):
    """
    logging.Formatter mit Zeit in UTC, ISO 8601 mit Millisekunden und "Z".

    Ausserhalb einer Anfrage setzt der Filter von django_guid die Correlation-Id
    auf None; dann steht "-" im Feld wie in radish/logging.
    """

    # staticmethod: time.gmtime ist hier keine Methode, sie bekommt nur die Sekunden.
    converter = staticmethod(time.gmtime)
    default_time_format = "%Y-%m-%dT%H:%M:%S"
    default_msec_format = "%s.%03dZ"

    def format(self, record: logging.LogRecord) -> str:
        if getattr(record, "correlation_id", None) is None:
            record.correlation_id = EMPTY_FIELD
        return super().format(record)


def log_level_from_environment() -> str:
    """Die Stufe aus RADISH_LOG_LEVEL; fehlt sie oder ist sie unbekannt, INFO."""
    text: str = os.environ.get(LOG_LEVEL_VARIABLE, "").strip().upper()
    return text if text in LOG_LEVELS else DEFAULT_LOG_LEVEL


def warn_unknown_log_level() -> None:
    """
    Meldet einen unbekannten Wert in RADISH_LOG_LEVEL -- erst, wenn das Log
    eingerichtet ist (config/wsgi.py), wie radish/logging es tut.
    """
    text: str = os.environ.get(LOG_LEVEL_VARIABLE, "").strip()
    if text and text.upper() not in LOG_LEVELS:
        _logger.warning("Unbekannte Stufe '%s' in %s -- es gilt %s.", text, LOG_LEVEL_VARIABLE, DEFAULT_LOG_LEVEL)


def build_logging_config(level: str) -> dict[str, object]:
    """
    Das dictConfig-Dict: ein Handler nach stdout am Root-Logger, alle anderen
    Logger geben nur weiter.

    Djangos eigener Konsolen-Handler schreibt nur bei DEBUG und haengt am
    Logger "django"; ersetzt durch keinen, geht auch ein Traceback aus
    django.request im Betrieb ins Log. gunicorn bringt fuer seine Logger eigene
    Handler mit; die fallen ebenso weg. django_guid meldet jede Anfrage auf
    INFO -- erst ab WARNING (ungueltige Id im Header) gehoert das ins Log.
    """
    return {
        "version": 1,
        "disable_existing_loggers": False,
        "filters": {
            "correlation_id": {"()": "django_guid.log_filters.CorrelationId"},
        },
        "formatters": {
            "radish": {"class": "config.log_config.RadishFormatter", "format": LOG_FORMAT},
        },
        "handlers": {
            "stdout": {
                "class": "logging.StreamHandler",
                "stream": "ext://sys.stdout",
                "formatter": "radish",
                "filters": ["correlation_id"],
            },
        },
        "root": {"level": level, "handlers": ["stdout"]},
        "loggers": {
            "django": {"handlers": [], "propagate": True},
            "django_guid": {"level": "WARNING", "handlers": [], "propagate": True},
            "gunicorn.error": {"handlers": [], "propagate": True},
            "gunicorn.access": {"handlers": [], "propagate": True},
        },
    }


LOGGING: dict[str, object] = build_logging_config(log_level_from_environment())
