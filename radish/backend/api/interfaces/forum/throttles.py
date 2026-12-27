"""
Wie oft ein Benutzer Bilder hochladen darf (ADR 9). Gezaehlt wird jeder Versuch, auch
einer, der danach scheitert, und im Speicher des Prozesses: ein Neustart beginnt von vorn.
"""

from math import ceil

from rest_framework.exceptions import ErrorDetail, Throttled
from rest_framework.throttling import UserRateThrottle


class UploadPerMinuteThrottle(UserRateThrottle):
    """Bremst Skripte: jedes Bild kostet beim Neukodieren Rechenzeit."""

    scope = "forum_upload_minute"
    rate = "10/min"


class UploadPerDayThrottle(UserRateThrottle):
    """Begrenzt, wie viel Platz ein Benutzer am Tag in der Datenbank belegt."""

    scope = "forum_upload_day"
    rate = "100/day"


def too_many_uploads(wait: float | None) -> Throttled:
    """Der Fehler fuer zu viele Uploads, auf Deutsch.

    Args:
        wait: Sekunden bis zum naechsten erlaubten Versuch, None, wenn unbekannt.

    Returns:
        Der Fehler; DRF macht daraus 429 mit dem Header "Retry-After".
    """
    error: Throttled = Throttled(wait)
    minutes: int = max(1, ceil((wait or 0) / 60))
    # Nicht ueber den Konstruktor: der haengt einen englischen Satz an die Meldung.
    error.detail = ErrorDetail(f"Zu viele Bilder hochgeladen. Bitte in {minutes} Min. noch einmal versuchen.")
    return error
