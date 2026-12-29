"""
Die Bilder der Artikel, je Artikel hoechstens eines; bei einer Fraktion ist es das
Banner. Gespeichert wird immer eine neu kodierte PNG (api/domain/images.py).
"""

import logging
from typing import NamedTuple
from uuid import UUID, uuid4

from api.domain.caching import invalidate
from api.domain.errors import Invalid, NotFound
from api.domain.fraktionen.articles import ARTICLES_AREA, ArticleDocument, article, article_not_found
from api.domain.images import ENCODED_BYTES_MAX, clean_png, release_connection
from api.models.fraktionen import Article, ArticleKind
from api.models.fraktionen.article import BANNER_BYTES_MAX, ENTRY_IMAGE_BYTES_MAX

logger = logging.getLogger(__name__)


class ImageLimits(NamedTuple):
    """Wie gross ein Bild sein darf, in Byte: beim Hochladen und nach dem Neukodieren."""

    uploaded: int
    encoded: int


BANNER_LIMITS: ImageLimits = ImageLimits(BANNER_BYTES_MAX, 25 * 1024 * 1024)
ENTRY_LIMITS: ImageLimits = ImageLimits(ENTRY_IMAGE_BYTES_MAX, ENCODED_BYTES_MAX)


def set_image(article_id: int, data: bytes) -> ArticleDocument:
    """Gibt einem Artikel ein Bild oder ersetzt sein bisheriges.

    Args:
        article_id: Id des Artikels.
        data: Die hochgeladenen Bytes; gespeichert wird, was clean_png daraus macht.

    Returns:
        Der Artikel mit der Id des neuen Bildes.

    Raises:
        NotFound: Es gibt keinen Artikel mit dieser Id.
        Invalid: Das Bild ist keine heile PNG oder zu gross fuer diese Art (Feld "file").
        Busy: Gerade werden zu viele Bilder verarbeitet (clean_png).
    """
    limits: ImageLimits = _limits_of(article(article_id))
    if len(data) > limits.uploaded:
        raise Invalid(f"Höchstens {limits.uploaded // (1024 * 1024)} MB je Bild.", "file")
    release_connection()
    image: bytes = clean_png(data, limits.encoded)
    # Ohne Sperre: Es ist eine einzige Anweisung, und das letzte Bild gewinnt.
    Article.objects.filter(pk=article_id).update(image=image, image_id=uuid4())
    invalidate(ARTICLES_AREA)
    # Wurde der Artikel inzwischen geloescht, faellt das hier auf.
    changed: ArticleDocument = article(article_id)
    logger.info("Bild des Artikels %d (%s) gesetzt.", article_id, changed["kind"])
    return changed


def remove_image(article_id: int) -> None:
    """Entfernt das Bild eines Artikels, endgueltig; ohne Bild aendert sich nichts.

    Args:
        article_id: Id des Artikels.

    Raises:
        NotFound: Es gibt keinen Artikel mit dieser Id.
    """
    if not Article.objects.filter(pk=article_id).update(image=None, image_id=None):
        raise article_not_found()
    invalidate(ARTICLES_AREA)
    logger.info("Bild des Artikels %d entfernt.", article_id)


def article_image(image_id: UUID) -> bytes:
    """Laedt ein Bild.

    Args:
        image_id: Id des Bildes, wie sie der Artikel nennt.

    Returns:
        Die PNG. Zu einer Id sind es immer dieselben Bytes.

    Raises:
        NotFound: Es gibt kein Bild mit dieser Id (mehr).
    """
    image: bytes | None = Article.objects.filter(image_id=image_id).values_list("image", flat=True).first()
    if image is None:
        raise _image_not_found()
    return bytes(image)


def check_image_exists(image_id: UUID) -> None:
    """Prueft, dass es ein Bild noch gibt, ohne es zu laden.

    Args:
        image_id: Id des Bildes.

    Raises:
        NotFound: Es gibt kein Bild mit dieser Id (mehr).
    """
    if not Article.objects.filter(image_id=image_id).exists():
        raise _image_not_found()


def _limits_of(entry: ArticleDocument) -> ImageLimits:
    return BANNER_LIMITS if entry["kind"] == ArticleKind.FACTION else ENTRY_LIMITS


def _image_not_found() -> NotFound:
    return NotFound("Dieses Bild gibt es nicht.")
