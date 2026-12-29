"""
Der Cache fuer selten geaenderte Seiten (api/domain/caching.py): wo er liegt und
wie lange was gilt. Die Defaults stehen nur hier; jede Variable laesst sich ueber
die Umgebung setzen. Leer gilt wie nicht gesetzt, damit deploy/docker-compose.yaml
sie durchreichen kann, ohne den Default zu wiederholen.

Verworfen wird bei jeder Aenderung sofort, die Dauer ist nur ein Netz fuer das, was
am Code vorbei geschrieben wird. Deshalb darf sie lang sein. 0 Sekunden schalten
den Cache eines Bereichs ab.
"""

import os
from datetime import datetime, time
from zoneinfo import ZoneInfo

from django.core.exceptions import ImproperlyConfigured

_THIRTY_DAYS: str = str(30 * 24 * 60 * 60)

DEFAULTS: dict[str, str] = {
    # Regeln, Konsequenzen und der Text der Regelseite im Forum.
    "RADISH_CACHE_FORUM_RULES_SECONDS": _THIRTY_DAYS,
    # Die Liste der Topics.
    "RADISH_CACHE_FORUM_TOPICS_SECONDS": _THIRTY_DAYS,
    # Die Beitraege von "Radish sucht".
    "RADISH_CACHE_WANTED_SECONDS": _THIRTY_DAYS,
    # Die Seiten der Fraktionen: Armeekatalog und Artikel.
    "RADISH_CACHE_FACTIONS_SECONDS": _THIRTY_DAYS,
    # Die News verfallen jeden Tag um diese Uhrzeit, in dieser Zeitzone.
    "RADISH_CACHE_NEWS_RESET_TIME": "00:00",
    "RADISH_CACHE_TIME_ZONE": "Europe/Berlin",
}

# Im Speicher des Prozesses, das reicht fuer einen Backend-Prozess (ADR 12). Zwei
# Caches, damit die Seiten die Zaehler der Throttles (ADR 9) nicht verdraengen.
CACHES: dict[str, dict[str, str]] = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
    },
    "pages": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "pages",
    },
}


def seconds(name: str) -> int:
    """Liest eine Dauer.

    Args:
        name: Die Variable, eine aus DEFAULTS.

    Returns:
        Die Dauer in Sekunden, mindestens 0.

    Raises:
        ImproperlyConfigured: Der Wert ist keine ganze Zahl ab 0.
    """
    value: str = _value(name)
    if not value.isdecimal():
        raise ImproperlyConfigured(f"{name} muss eine Zahl von Sekunden sein: {value!r}")
    return int(value)


def time_of_day(name: str) -> time:
    """Liest eine Uhrzeit.

    Args:
        name: Die Variable, eine aus DEFAULTS.

    Returns:
        Die Uhrzeit, ohne Zeitzone.

    Raises:
        ImproperlyConfigured: Der Wert hat nicht die Form HH:MM.
    """
    value: str = _value(name)
    try:
        return datetime.strptime(value, "%H:%M").time()
    except ValueError as error:
        raise ImproperlyConfigured(f"{name} muss eine Uhrzeit wie 00:00 sein: {value!r}") from error


def time_zone(name: str) -> ZoneInfo:
    """Liest eine Zeitzone.

    Args:
        name: Die Variable, eine aus DEFAULTS.

    Returns:
        Die Zeitzone.

    Raises:
        ImproperlyConfigured: Diese Zeitzone gibt es nicht.
    """
    value: str = _value(name)
    try:
        return ZoneInfo(value)
    # Unbekannt ist ein KeyError, ein Pfad ein ValueError, ein Verzeichnis wie "Europe" ein OSError.
    except (KeyError, ValueError, OSError) as error:
        raise ImproperlyConfigured(f"{name} muss eine Zeitzone wie Europe/Berlin sein: {value!r}") from error


def _value(name: str) -> str:
    return os.environ.get(name, "").strip() or DEFAULTS[name]
