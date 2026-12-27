"""
Die Bilder unter einem Post. Anhaengen und entfernen kann sie nur der Autor,
solange der Thread offen ist; wie in posts.py heissen diese Funktionen ..._own_....
Ein Forum-Admin loescht nur den ganzen Post, seine Anhaenge verschwinden mit.
"""

import logging
from collections import defaultdict
from typing import TypedDict
from uuid import UUID

from django.db import connection, transaction

from api.domain.errors import Conflict, NotFound
from api.domain.forum.images import clean_png
from api.domain.forum.post_locks import locked_own_post_in_open_thread
from api.models.forum import Attachment, Post
from api.models.forum.attachment import ATTACHMENTS_PER_POST_MAX

logger = logging.getLogger(__name__)


class AttachmentDocument(TypedDict):
    """Ein Anhang, wie ihn die API nach dem Hochladen liefert; das Bild selbst liefert attachment_image."""

    id: UUID


def add_own_attachment(post_id: int, author_id: int, data: bytes) -> AttachmentDocument:
    """Haengt ein Bild an einen eigenen Post, solange der Thread offen ist.

    Am Post aendert sich sonst nichts, auch nicht updated_at.

    Args:
        post_id: Id des Posts.
        author_id: Wer anhaengen will.
        data: Die hochgeladenen Bytes; gespeichert wird, was clean_png daraus macht.

    Returns:
        Der gespeicherte Anhang.

    Raises:
        Invalid: Das Bild ist keine heile PNG oder zu gross (clean_png).
        NotFound: Es gibt keinen Post mit dieser Id.
        Forbidden: Der Post gehoert einem anderen.
        Conflict: Der Thread ist geschlossen, oder der Post hat schon
            ATTACHMENTS_PER_POST_MAX Anhaenge.
        Busy: Gerade werden zu viele Bilder verarbeitet (clean_png).
    """
    # Zweimal geprueft: vorher, damit nur neu kodiert wird, was der Benutzer
    # anhaengen darf, und nachher, weil sich das inzwischen geaendert haben kann.
    with transaction.atomic():
        _locked_own_post_with_room(post_id, author_id)
    _release_connection()
    image: bytes = clean_png(data)
    with transaction.atomic():
        post: Post = _locked_own_post_with_room(post_id, author_id)
        attachment: Attachment = Attachment.objects.create(post=post, data=image)
    logger.info("Anhang %s an Post %d angelegt.", attachment.id, post_id)
    return {"id": attachment.id}


def delete_own_attachment(attachment_id: UUID, author_id: int) -> None:
    """Entfernt ein Bild von einem eigenen Post, endgueltig, solange der Thread offen ist.

    Args:
        attachment_id: Id des Anhangs.
        author_id: Wer entfernen will.

    Raises:
        NotFound: Es gibt keinen Anhang mit dieser Id.
        Forbidden: Der Post gehoert einem anderen.
        Conflict: Der Thread ist geschlossen.
    """
    with transaction.atomic():
        post: Post = locked_own_post_in_open_thread(_post_id_of(attachment_id), author_id)
        deleted: int
        deleted, _ = post.attachments.filter(id=attachment_id).delete()
        # Bis der Post gesperrt war, kann ihn eine andere Anfrage entfernt haben.
        if not deleted:
            raise _not_found()
    logger.info("Anhang %s von Post %d entfernt.", attachment_id, post.id)


def attachment_image(attachment_id: UUID) -> bytes:
    """Laedt das Bild eines Anhangs, auch aus einem geschlossenen Thread.

    Args:
        attachment_id: Id des Anhangs.

    Returns:
        Die PNG. Zu einer Id sind es immer dieselben Bytes.

    Raises:
        NotFound: Es gibt keinen Anhang mit dieser Id.
    """
    image: bytes | None = Attachment.objects.filter(id=attachment_id).values_list("data", flat=True).first()
    if image is None:
        raise _not_found()
    return bytes(image)


def check_attachment_exists(attachment_id: UUID) -> None:
    """Prueft, dass es einen Anhang noch gibt, ohne sein Bild zu laden.

    Args:
        attachment_id: Id des Anhangs.

    Raises:
        NotFound: Es gibt keinen Anhang mit dieser Id.
    """
    if not Attachment.objects.filter(id=attachment_id).exists():
        raise _not_found()


def attachment_ids_of(post_ids: list[int]) -> dict[int, list[UUID]]:
    """Sucht die Anhaenge mehrerer Posts mit einer Abfrage, ohne die Bilder zu laden.

    Args:
        post_ids: Ids der Posts.

    Returns:
        Je Post die Ids seiner Anhaenge, der aelteste zuerst; leer fuer einen Post ohne.
    """
    ids: defaultdict[int, list[UUID]] = defaultdict(list)
    post_id: int
    attachment_id: UUID
    for post_id, attachment_id in (
        Attachment.objects.filter(post_id__in=post_ids).order_by("created_at").values_list("post_id", "id")
    ):
        ids[post_id].append(attachment_id)
    return ids


def _locked_own_post_with_room(post_id: int, author_id: int) -> Post:
    post: Post = locked_own_post_in_open_thread(post_id, author_id)
    if post.attachments.count() >= ATTACHMENTS_PER_POST_MAX:
        raise Conflict(f"Ein Post hat höchstens {ATTACHMENTS_PER_POST_MAX} Anhänge.")
    return post


def _release_connection() -> None:
    # Sonst haelt die Anfrage sie bis zum Ende: zehn wartende Uploads, und der Pool
    # (config/settings.py) ist fuer alle leer. Die naechste Abfrage holt eine neue.
    # In einer Transaktion (Tests) ginge mit der Verbindung auch diese verloren.
    if not connection.in_atomic_block:
        connection.close()


def _post_id_of(attachment_id: UUID) -> int:
    post_id: int | None = Attachment.objects.filter(id=attachment_id).values_list("post_id", flat=True).first()
    if post_id is None:
        raise _not_found()
    return post_id


def _not_found() -> NotFound:
    return NotFound("Diesen Anhang gibt es nicht.")
