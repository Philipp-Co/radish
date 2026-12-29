"""
Die Threads des Forums. Was nur der Autor darf, heisst ..._own_...; die Funktionen
ohne diesen Zusatz sind fuer Forum-Admins und fragen nicht nach dem Autor. Wer
Admin ist, prueft die Interface-Schicht.
"""

import logging
from datetime import datetime
from typing import TypedDict

from django.core.paginator import Page, Paginator
from django.db import transaction
from django.db.models import Count
from django.utils import timezone

from api.domain.caching import invalidate
from api.domain.errors import Conflict, Forbidden, NotFound
from api.domain.forum.authors import AuthorIdentity, saved_author
from api.domain.forum.topics import TOPICS_AREA, locked_topic, topic_document
from api.models.forum import Thread, Topic

logger = logging.getLogger(__name__)

# So viele Threads gibt es hoechstens auf einmal.
PAGE_SIZE: int = 20
# So viele Threads zeigt der Hub.
NEWEST_COUNT: int = 3


class ThreadSummary(TypedDict):
    """Ein Thread in der Liste eines Topics, ohne seinen Inhalt."""

    id: int
    topic_id: int
    title: str
    description: str
    author_name: str
    # Ob der Leser selbst der Autor ist; seine Id verlaesst das Backend nicht.
    is_author: bool
    is_closed: bool
    created_at: datetime
    updated_at: datetime | None
    post_count: int


class ThreadDocument(ThreadSummary):
    """Ein einzelner Thread, wie ihn die API liefert."""

    content: str


class ThreadPageDocument(TypedDict):
    """Eine Seite der Threads, wie sie die API liefert; page ist die tatsaechlich gelieferte."""

    threads: list[ThreadSummary]
    count: int
    page: int
    page_size: int


class NewestThreadsDocument(TypedDict):
    """Die neuesten Threads des ganzen Forums samt Inhalt, wie sie die API liefert."""

    threads: list[ThreadDocument]


def threads_page(topic_id: int, reader_id: int, closed: bool, number: str | None) -> ThreadPageDocument:
    """Laedt eine Seite der Threads eines Topics, der neueste zuerst.

    Args:
        topic_id: Id des Topics.
        reader_id: Wer liest; bestimmt is_author.
        closed: True liefert nur geschlossene Threads, False nur offene.
        number: Die gewuenschte Seite ab 1, ungeprueft. Ungueltige Werte ergeben
            Seite 1, zu grosse die letzte.

    Returns:
        Hoechstens PAGE_SIZE Threads; count zaehlt alle offenen bzw. geschlossenen.

    Raises:
        NotFound: Es gibt kein Topic mit dieser Id.
    """
    topic_document(topic_id)
    page: Page[Thread] = Paginator(
        Thread.objects.filter(topic_id=topic_id, is_closed=closed).select_related("author").order_by("-id"), PAGE_SIZE
    ).get_page(number)
    return {
        "threads": _summaries(list(page.object_list), reader_id),
        "count": page.paginator.count,
        "page": page.number,
        "page_size": PAGE_SIZE,
    }


def newest_threads(reader_id: int) -> NewestThreadsDocument:
    """Laedt die zuletzt angelegten offenen Threads aus allen Topics.

    Args:
        reader_id: Wer liest; bestimmt is_author.

    Returns:
        Hoechstens NEWEST_COUNT Threads samt Inhalt, der neueste zuerst; leer, wenn es keine offenen gibt.
    """
    newest: list[Thread] = list(
        Thread.objects.filter(is_closed=False).select_related("author").order_by("-id")[:NEWEST_COUNT]
    )
    return {
        "threads": [
            {**summary, "content": thread.content}
            for thread, summary in zip(newest, _summaries(newest, reader_id), strict=True)
        ]
    }


def thread_document(thread_id: int, reader_id: int) -> ThreadDocument:
    """Laedt einen Thread, auch einen geschlossenen.

    Args:
        thread_id: Id des Threads.
        reader_id: Wer liest; bestimmt is_author.

    Returns:
        Der Thread samt Inhalt, ohne seine Posts.

    Raises:
        NotFound: Es gibt keinen Thread mit dieser Id.
    """
    thread: Thread | None = Thread.objects.select_related("author").filter(id=thread_id).first()
    if thread is None:
        raise _not_found()
    return {**_summary(thread, reader_id, thread.posts.count()), "content": thread.content}


def create_thread(
    topic_id: int, identity: AuthorIdentity, title: str, description: str, content: str
) -> ThreadDocument:
    """Legt einen offenen Thread in einem Topic an.

    Args:
        topic_id: Id des Topics.
        identity: Der Autor.
        title: Die Ueberschrift; Laenge und Leere aller Texte prueft der Serializer.
        description: Die Beschreibung, reiner Text.
        content: Der Inhalt, reiner Text.

    Returns:
        Der gespeicherte Thread.

    Raises:
        NotFound: Es gibt kein Topic mit dieser Id.
    """
    with transaction.atomic():
        thread: Thread = Thread.objects.create(
            author=saved_author(identity),
            topic=locked_topic(topic_id),
            title=title,
            description=description,
            content=content,
        )
        invalidate(TOPICS_AREA)
    logger.info("Thread %d in Topic %d angelegt.", thread.id, topic_id)
    return thread_document(thread.id, identity.id)


def update_own_thread(thread_id: int, author_id: int, title: str, description: str, content: str) -> ThreadDocument:
    """Ersetzt die Texte eines eigenen, offenen Threads.

    Args:
        thread_id: Id des Threads.
        author_id: Wer aendern will.
        title: Die neue Ueberschrift, geprueft wie bei create_thread.
        description: Die neue Beschreibung.
        content: Der neue Inhalt.

    Returns:
        Der geaenderte Thread, updated_at ist jetzt.

    Raises:
        NotFound: Es gibt keinen Thread mit dieser Id.
        Forbidden: Der Thread gehoert einem anderen.
        Conflict: Der Thread ist geschlossen.
    """
    with transaction.atomic():
        thread: Thread = _locked_own_open_thread(thread_id, author_id)
        thread.title = title
        thread.description = description
        thread.content = content
        thread.updated_at = timezone.now()
        thread.save()
    logger.info("Thread %d geaendert.", thread_id)
    return thread_document(thread_id, author_id)


def set_thread_closed(thread_id: int, reader_id: int, closed: bool) -> ThreadDocument:
    """Schliesst einen Thread oder oeffnet ihn wieder; nur fuer Forum-Admins, auch der Autor darf es nicht.

    Args:
        thread_id: Id des Threads.
        reader_id: Der Admin; bestimmt nur is_author.
        closed: Der neue Zustand; ist er es schon, aendert sich nichts.

    Returns:
        Der Thread im neuen Zustand; updated_at bleibt.

    Raises:
        NotFound: Es gibt keinen Thread mit dieser Id.
    """
    with transaction.atomic():
        thread: Thread = locked_thread(thread_id)
        thread.is_closed = closed
        thread.save(update_fields=["is_closed"])
        invalidate(TOPICS_AREA)
    logger.info("Thread %d %s.", thread_id, "geschlossen" if closed else "geoeffnet")
    return thread_document(thread_id, reader_id)


def move_thread(thread_id: int, reader_id: int, topic_id: int) -> ThreadDocument:
    """Verschiebt einen Thread samt Posts in ein anderes Topic; nur fuer Forum-Admins.

    Args:
        thread_id: Id des Threads, offen oder geschlossen.
        reader_id: Der Admin; bestimmt nur is_author.
        topic_id: Id des neuen Topics; ist es das bisherige, aendert sich nichts.

    Returns:
        Der Thread im neuen Topic; updated_at bleibt.

    Raises:
        NotFound: Es gibt den Thread oder das Topic nicht.
    """
    with transaction.atomic():
        # Erst das Topic, dann der Thread: die Sperrreihenfolge im Forum.
        topic: Topic = locked_topic(topic_id)
        thread: Thread = locked_thread(thread_id)
        thread.topic = topic
        thread.save(update_fields=["topic"])
        invalidate(TOPICS_AREA)
    logger.info("Thread %d nach Topic %d verschoben.", thread_id, topic_id)
    return thread_document(thread_id, reader_id)


def delete_own_thread(thread_id: int, author_id: int) -> None:
    """Loescht einen eigenen, offenen Thread samt allen Posts, endgueltig.

    Args:
        thread_id: Id des Threads.
        author_id: Wer loeschen will.

    Raises:
        NotFound: Es gibt keinen Thread mit dieser Id.
        Forbidden: Der Thread gehoert einem anderen.
        Conflict: Der Thread ist geschlossen; dann loescht ihn nur noch delete_thread.
    """
    with transaction.atomic():
        _locked_own_open_thread(thread_id, author_id).delete()
        invalidate(TOPICS_AREA)
    logger.info("Thread %d vom Autor geloescht.", thread_id)


def delete_thread(thread_id: int) -> None:
    """Loescht einen beliebigen Thread samt allen Posts, auch einen geschlossenen; nur fuer Forum-Admins.

    Args:
        thread_id: Id des Threads.

    Raises:
        NotFound: Es gibt keinen Thread mit dieser Id.
    """
    with transaction.atomic():
        locked_thread(thread_id).delete()
        invalidate(TOPICS_AREA)
    logger.info("Thread %d von einem Admin geloescht.", thread_id)


def locked_thread(thread_id: int) -> Thread:
    """Laedt einen Thread und sperrt ihn bis zum Ende der Transaktion.

    Args:
        thread_id: Id des Threads.

    Returns:
        Der gesperrte Thread; bis dahin schliesst und loescht ihn kein anderer.

    Raises:
        NotFound: Es gibt keinen Thread mit dieser Id.
    """
    thread: Thread | None = Thread.objects.select_for_update(no_key=True).filter(id=thread_id).first()
    if thread is None:
        raise _not_found()
    return thread


def check_open(thread: Thread) -> None:
    """Prueft, dass sich in einem Thread noch schreiben laesst.

    Args:
        thread: Der Thread, gesperrt; sonst kann er gleich danach geschlossen werden.

    Raises:
        Conflict: Der Thread ist geschlossen.
    """
    if thread.is_closed:
        raise Conflict("Der Thread ist geschlossen.")


def check_thread_exists(thread_id: int) -> None:
    """Prueft, dass es einen Thread gibt, offen oder geschlossen.

    Args:
        thread_id: Id des Threads.

    Raises:
        NotFound: Es gibt keinen Thread mit dieser Id.
    """
    if not Thread.objects.filter(id=thread_id).exists():
        raise _not_found()


def _locked_own_open_thread(thread_id: int, author_id: int) -> Thread:
    thread: Thread = locked_thread(thread_id)
    if thread.author_id != author_id:
        raise Forbidden("Das darf nur der Autor des Threads.")
    check_open(thread)
    return thread


def _post_counts(thread_ids: list[int]) -> dict[int, int]:
    return dict(
        Thread.objects.filter(id__in=thread_ids).annotate(post_count=Count("posts")).values_list("id", "post_count")
    )


def _summaries(threads: list[Thread], reader_id: int) -> list[ThreadSummary]:
    post_counts: dict[int, int] = _post_counts([thread.id for thread in threads])
    # Ein eben geloeschter Thread fehlt in post_counts.
    return [_summary(thread, reader_id, post_counts.get(thread.id, 0)) for thread in threads]


def _summary(thread: Thread, reader_id: int, post_count: int) -> ThreadSummary:
    return {
        "id": thread.id,
        "topic_id": thread.topic_id,
        "title": thread.title,
        "description": thread.description,
        "author_name": thread.author.name,
        "is_author": thread.author_id == reader_id,
        "is_closed": thread.is_closed,
        "created_at": thread.created_at,
        "updated_at": thread.updated_at,
        "post_count": post_count,
    }


def _not_found() -> NotFound:
    return NotFound("Diesen Thread gibt es nicht.")
