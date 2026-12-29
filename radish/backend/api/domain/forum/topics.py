"""
Die Topics des Forums: Forum-Admins pflegen sie, lesen kann sie jeder Benutzer des
Forums. Wer was darf, prueft die Interface-Schicht. Aus api importiert das Forum nur
seine Tabellen und die fachlichen Fehler (ADR 6).
"""

import logging
from typing import TypedDict

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import Count, Q, QuerySet

from api.domain.caching import cached, invalidate
from api.domain.errors import Conflict, NotFound
from api.models.forum import Thread, Topic

logger = logging.getLogger(__name__)

# Der Cache-Bereich der Liste. Sie zaehlt die offenen Threads, deshalb verwirft ihn
# auch threads.py.
TOPICS_AREA: str = "forum.topics"


class TopicDocument(TypedDict):
    """Ein Topic, wie es die API liefert; geschlossene Threads zaehlen nicht mit."""

    id: int
    name: str
    description: str
    open_thread_count: int


def all_topics() -> list[TopicDocument]:
    """Laedt alle Topics, nach Namen sortiert, aus dem Cache, wenn sie dort stehen."""
    return cached(
        TOPICS_AREA,
        "all",
        lambda: _documents(Topic.objects.order_by("name")),
        lambda: settings.CACHE_FORUM_TOPICS_SECONDS,
    )


def topic_document(topic_id: int) -> TopicDocument:
    """Laedt ein Topic.

    Args:
        topic_id: Id des Topics.

    Returns:
        Das Topic mit der Zahl seiner offenen Threads.

    Raises:
        NotFound: Es gibt kein Topic mit dieser Id.
    """
    documents: list[TopicDocument] = _documents(Topic.objects.filter(id=topic_id))
    if not documents:
        raise _not_found()
    return documents[0]


def create_topic(name: str, description: str) -> TopicDocument:
    """Legt ein Topic an.

    Args:
        name: Der Name; Laenge und Leere prueft der Serializer.
        description: Die Beschreibung, reiner Text; geprueft wie der Name.

    Returns:
        Das gespeicherte Topic.

    Raises:
        Conflict: Der Name ist vergeben (Feld "name").
    """
    topic: Topic = Topic(name=name, description=description)
    _save(topic)
    invalidate(TOPICS_AREA)
    logger.info("Topic %d angelegt.", topic.id)
    return topic_document(topic.id)


def update_topic(topic_id: int, name: str, description: str) -> TopicDocument:
    """Ersetzt Name und Beschreibung; die Threads bleiben.

    Args:
        topic_id: Id des Topics.
        name: Der neue Name, geprueft wie bei create_topic.
        description: Die neue Beschreibung, geprueft wie bei create_topic.

    Returns:
        Das geaenderte Topic.

    Raises:
        NotFound: Es gibt kein Topic mit dieser Id.
        Conflict: Ein anderes Topic hat diesen Namen (Feld "name").
    """
    with transaction.atomic():
        topic: Topic = locked_topic(topic_id)
        topic.name = name
        topic.description = description
        _save(topic)
        invalidate(TOPICS_AREA)
    logger.info("Topic %d geaendert.", topic_id)
    return topic_document(topic_id)


def delete_topic(topic_id: int) -> None:
    """Loescht ein Topic samt allen Threads und Posts, endgueltig.

    Args:
        topic_id: Id des Topics.

    Raises:
        NotFound: Es gibt kein Topic mit dieser Id.
    """
    with transaction.atomic():
        topic: Topic = locked_topic(topic_id)
        # Auch die Threads: ein Post, der gerade dazukommt, zeigte sonst auf einen
        # geloeschten Thread. list() fuehrt die Abfrage aus, erst sie sperrt.
        list(Thread.objects.select_for_update().filter(topic=topic).order_by("id").values_list("id"))
        topic.delete()
        invalidate(TOPICS_AREA)
    logger.info("Topic %d geloescht.", topic_id)


def locked_topic(topic_id: int) -> Topic:
    """Laedt ein Topic und sperrt es bis zum Ende der Transaktion.

    Args:
        topic_id: Id des Topics.

    Returns:
        Das gesperrte Topic. Wer darin einen Thread anlegt, kommt so einem
        gleichzeitigen delete_topic nicht in die Quere.

    Raises:
        NotFound: Es gibt kein Topic mit dieser Id.
    """
    topic: Topic | None = Topic.objects.select_for_update(no_key=True).filter(id=topic_id).first()
    if topic is None:
        raise _not_found()
    return topic


def _documents(topics: QuerySet[Topic]) -> list[TopicDocument]:
    return [
        {
            "id": topic.id,
            "name": topic.name,
            "description": topic.description,
            "open_thread_count": topic.open_thread_count,
        }
        for topic in topics.annotate(open_thread_count=Count("threads", filter=Q(threads__is_closed=False)))
    ]


def _save(topic: Topic) -> None:
    try:
        # Eigener Savepoint: nach dem Fehler bleibt eine umgebende Transaktion benutzbar.
        with transaction.atomic():
            topic.save()
    except IntegrityError as error:
        raise Conflict("Ein Topic mit diesem Namen gibt es schon.", field="name") from error


def _not_found() -> NotFound:
    return NotFound("Dieses Topic gibt es nicht.")
