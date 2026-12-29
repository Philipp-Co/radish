"""
Hochgeladene Bilder neu kodieren. Gespeichert werden nie die Bytes eines
Benutzers, sondern eine neue PNG aus seinen Pixeln: So kommt nichts mit, was in
der Datei sonst noch steckt. Nur diese Datei benutzt Pillow.

Ein gemeinsamer Baustein ohne Fachlichkeit: auch unabhaengige Subsysteme duerfen ihn
benutzen (ADR 11), er selbst kennt keines.
"""

import logging
from io import BytesIO
from threading import BoundedSemaphore

from django.db import connection
from PIL import Image

from api.domain.errors import Busy, Invalid

logger = logging.getLogger(__name__)

# So viele Pixel darf ein Bild je Seite hoechstens haben.
PIXELS_MAX: int = 4096
# So gross darf das Ergebnis sein, in Byte, wenn der Aufrufer nichts anderes sagt. Mehr als beim Hochladen, denn eine
# stark optimierte PNG waechst beim Neukodieren.
ENCODED_BYTES_MAX: int = 10 * 1024 * 1024
# Halb so lange wie der Standard, 6, bei etwas groesseren Dateien: daphne bricht eine
# Anfrage nach 25 Sekunden ab (docker/backend/entrypoint.sh).
COMPRESS_LEVEL: int = 3

# Ein Bild belegt ausgepackt bis zu 64 MB, dazu Kopien: nicht beliebig viele zugleich.
_slots: BoundedSemaphore = BoundedSemaphore(2)
# So lange wartet ein Bild auf einen Platz; laenger staut sich nur mehr an.
SLOT_WAIT_SECONDS: float = 5


def clean_png(data: bytes, encoded_bytes_max: int = ENCODED_BYTES_MAX) -> bytes:
    """Macht aus einer hochgeladenen PNG eine neue, die nur ihre Pixel und Transparenz enthaelt.

    Dauert bei grossen Bildern Sekunden und gehoert deshalb nicht in eine
    Transaktion, die Zeilen sperrt, und nicht in eine Anfrage, die solange eine
    Datenbankverbindung haelt (release_connection).

    Args:
        data: Die hochgeladenen Bytes; ihre Zahl begrenzt der Aufrufer.
        encoded_bytes_max: So viele Bytes darf die neue PNG hoechstens haben.

    Returns:
        Die neue PNG. Von einer animierten bleibt nur das erste Bild.

    Raises:
        Invalid: Es ist keine heile PNG, sie hat zu viele Pixel, oder das
            Ergebnis ist zu gross. Der Fehler haengt am Feld "file".
        Busy: Nach SLOT_WAIT_SECONDS war noch kein Platz frei.
    """
    # with kennt keine Frist, freigegeben wird unten im finally.
    # pylint: disable-next=consider-using-with
    if not _slots.acquire(timeout=SLOT_WAIT_SECONDS):
        logger.warning("Kein Platz zum Neukodieren frei, Bild abgelehnt.")
        raise Busy("Gerade werden zu viele Bilder verarbeitet. Bitte gleich noch einmal versuchen.")
    try:
        encoded: bytes = _cleaned(data)
    finally:
        _slots.release()
    if len(encoded) > encoded_bytes_max:
        raise Invalid("Das Bild ist zu groß. Bitte verkleinern.", "file")
    return encoded


def release_connection() -> None:
    """Gibt die Datenbankverbindung der Anfrage zurueck, bevor etwas lange dauert.

    Sonst haelt die Anfrage sie bis zum Ende: zehn wartende Uploads, und der Pool
    (config/settings.py) ist fuer alle leer. Die naechste Abfrage holt eine neue.
    """
    # In einer Transaktion (Tests) ginge mit der Verbindung auch diese verloren.
    if not connection.in_atomic_block:
        connection.close()


def _cleaned(data: bytes) -> bytes:
    try:
        return _encoded(_opened(data))
    except Invalid:
        raise
    except Image.DecompressionBombError as error:
        raise _too_many_pixels() from error
    # Bei kaputten Dateien wirft Pillow alles Moegliche, bis zum UnboundLocalError.
    # pylint: disable-next=broad-exception-caught
    except Exception as error:
        # Ohne den Text des Fehlers: er kann Inhalt der Datei nennen.
        logger.info("PNG nicht lesbar: %s", type(error).__name__)
        raise Invalid("Keine lesbare PNG-Datei.", "file") from error


def _opened(data: bytes) -> Image.Image:
    # Liest nur den Kopf; dekodiert wird erst nach der Pruefung.
    image: Image.Image = Image.open(BytesIO(data), formats=["PNG"])
    if max(image.size) > PIXELS_MAX:
        raise _too_many_pixels()
    return image


def _encoded(image: Image.Image) -> bytes:
    image.load()
    # Pillow schriebe sonst das Farbprofil wieder mit.
    image.info = {key: value for key, value in image.info.items() if key == "transparency"}
    output: BytesIO = BytesIO()
    image.save(output, "PNG", compress_level=COMPRESS_LEVEL)
    return output.getvalue()


def _too_many_pixels() -> Invalid:
    return Invalid(f"Höchstens {PIXELS_MAX} × {PIXELS_MAX} Pixel.", "file")
