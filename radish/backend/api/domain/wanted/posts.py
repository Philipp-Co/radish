"""
Die Beitraege von "Radish sucht": Admins pflegen sie, lesen kann sie jeder.
Das Subsystem kennt kein anderes; aus api importiert es nur seine Tabelle, die
fachlichen Fehler und den Cache.
"""

import logging
from datetime import datetime
from typing import TypedDict

from django.conf import settings
from django.db import transaction

from api.domain.caching import cached, invalidate
from api.domain.errors import NotFound
from api.models.wanted import WantedPost

logger = logging.getLogger(__name__)

# Der Cache-Bereich der Liste.
WANTED_AREA: str = "wanted"


class WantedPostDocument(TypedDict):
    """Ein Beitrag, wie ihn die API liefert, fuer Admins und Leser gleich."""

    id: int
    title: str
    text: str
    created_at: datetime


def post_document(post: WantedPost) -> WantedPostDocument:
    """Wandelt einen Beitrag in das Dokument der API um.

    Args:
        post: Der gespeicherte Beitrag.

    Returns:
        Id, Titel, Text und Zeitpunkt des Erstellens.
    """
    return {"id": post.id, "title": post.title, "text": post.text, "created_at": post.created_at}


def all_posts() -> list[WantedPost]:
    """Laedt alle Beitraege.

    Returns:
        Die Beitraege, der neueste zuerst; leer, wenn es keine gibt.
    """
    return list(WantedPost.objects.order_by("-id"))


def all_documents() -> list[WantedPostDocument]:
    """Liefert alle Beitraege fuer die API, aus dem Cache, wenn sie dort stehen.

    Returns:
        Die Dokumente in der Reihenfolge von all_posts.
    """
    return cached(
        WANTED_AREA,
        "all",
        lambda: [post_document(post) for post in all_posts()],
        lambda: settings.CACHE_WANTED_SECONDS,
    )


def create_post(title: str, text: str) -> WantedPost:
    """Legt einen Beitrag an.

    Args:
        title: Der Titel; Laenge und Leere prueft der Serializer.
        text: Der Text, reiner Text ohne Auszeichnung; geprueft wie der Titel.

    Returns:
        Der gespeicherte Beitrag.
    """
    post: WantedPost = WantedPost.objects.create(title=title, text=text)
    invalidate(WANTED_AREA)
    logger.info("Beitrag %d angelegt.", post.id)
    return post


def update_post(post_id: int, title: str, text: str) -> WantedPost:
    """Ersetzt Titel und Text eines Beitrags; der Zeitpunkt des Erstellens bleibt.

    Args:
        post_id: Id des Beitrags.
        title: Der neue Titel, geprueft wie bei create_post.
        text: Der neue Text, geprueft wie bei create_post.

    Returns:
        Der geaenderte Beitrag.

    Raises:
        NotFound: Es gibt keinen Beitrag mit dieser Id.
    """
    with transaction.atomic():
        # Gesperrt, damit ein gleichzeitiges Loeschen NotFound ergibt und save()
        # den Beitrag nicht neu anlegt.
        post: WantedPost | None = WantedPost.objects.select_for_update().filter(id=post_id).first()
        if post is None:
            raise _not_found()
        post.title = title
        post.text = text
        post.save()
        invalidate(WANTED_AREA)
    logger.info("Beitrag %d geaendert.", post_id)
    return post


def delete_post(post_id: int) -> None:
    """Loescht einen Beitrag.

    Args:
        post_id: Id des Beitrags.

    Raises:
        NotFound: Es gibt keinen Beitrag mit dieser Id.
    """
    deleted: int
    deleted, _ = WantedPost.objects.filter(id=post_id).delete()
    if not deleted:
        raise _not_found()
    invalidate(WANTED_AREA)
    logger.info("Beitrag %d geloescht.", post_id)


def _not_found() -> NotFound:
    return NotFound("Diesen Beitrag gibt es nicht.")
