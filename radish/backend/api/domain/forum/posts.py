"""
Die Posts unter einem Thread. Wie in threads.py heisst ..._own_..., was nur der
Autor darf; delete_post ist fuer Forum-Admins und fragt nicht nach dem Autor.
"""

import logging
from datetime import datetime
from typing import TypedDict

from django.core.paginator import Page, Paginator
from django.db import transaction
from django.utils import timezone

from api.domain.errors import Forbidden, NotFound
from api.domain.forum.authors import AuthorIdentity, saved_author
from api.domain.forum.threads import check_open, check_thread_exists, locked_thread
from api.models.forum import Post, Thread

logger = logging.getLogger(__name__)

# So viele Posts gibt es hoechstens auf einmal.
PAGE_SIZE: int = 20


class PostDocument(TypedDict):
    """Ein Post, wie ihn die API liefert."""

    id: int
    content: str
    author_name: str
    # Ob der Leser selbst der Autor ist; seine Id verlaesst das Backend nicht.
    is_author: bool
    created_at: datetime
    updated_at: datetime | None


class PostPageDocument(TypedDict):
    """Eine Seite der Posts, wie sie die API liefert; page ist die tatsaechlich gelieferte."""

    posts: list[PostDocument]
    count: int
    page: int
    page_size: int


def posts_page(thread_id: int, reader_id: int, number: str | None) -> PostPageDocument:
    """Laedt eine Seite der Posts eines Threads, der aelteste zuerst.

    Args:
        thread_id: Id des Threads, offen oder geschlossen.
        reader_id: Wer liest; bestimmt is_author.
        number: Die gewuenschte Seite ab 1, ungeprueft. Ungueltige Werte ergeben
            Seite 1, zu grosse die letzte.

    Returns:
        Hoechstens PAGE_SIZE Posts; count zaehlt alle des Threads.

    Raises:
        NotFound: Es gibt keinen Thread mit dieser Id.
    """
    check_thread_exists(thread_id)
    page: Page[Post] = Paginator(
        Post.objects.filter(thread_id=thread_id).select_related("author").order_by("id"), PAGE_SIZE
    ).get_page(number)
    return {
        "posts": [_document(post, reader_id) for post in page.object_list],
        "count": page.paginator.count,
        "page": page.number,
        "page_size": PAGE_SIZE,
    }


def create_post(thread_id: int, identity: AuthorIdentity, content: str) -> PostDocument:
    """Schreibt einen Post unter einen offenen Thread.

    Args:
        thread_id: Id des Threads.
        identity: Der Autor.
        content: Der Text, reiner Text; Laenge und Leere prueft der Serializer.

    Returns:
        Der gespeicherte Post.

    Raises:
        NotFound: Es gibt keinen Thread mit dieser Id.
        Conflict: Der Thread ist geschlossen.
    """
    with transaction.atomic():
        author_id: int = saved_author(identity).id
        thread: Thread = locked_thread(thread_id)
        check_open(thread)
        post: Post = Post.objects.create(thread=thread, author_id=author_id, content=content)
    logger.info("Post %d in Thread %d angelegt.", post.id, thread_id)
    return _document(post, identity.id)


def update_own_post(post_id: int, author_id: int, content: str) -> PostDocument:
    """Ersetzt den Text eines eigenen Posts, solange der Thread offen ist.

    Args:
        post_id: Id des Posts.
        author_id: Wer aendern will.
        content: Der neue Text, geprueft wie bei create_post.

    Returns:
        Der geaenderte Post, updated_at ist jetzt.

    Raises:
        NotFound: Es gibt keinen Post mit dieser Id.
        Forbidden: Der Post gehoert einem anderen.
        Conflict: Der Thread ist geschlossen.
    """
    with transaction.atomic():
        post: Post = _locked_own_post_in_open_thread(post_id, author_id)
        post.content = content
        post.updated_at = timezone.now()
        post.save()
    logger.info("Post %d geaendert.", post_id)
    return _document(post, author_id)


def delete_own_post(post_id: int, author_id: int) -> None:
    """Loescht einen eigenen Post, endgueltig, solange der Thread offen ist.

    Args:
        post_id: Id des Posts.
        author_id: Wer loeschen will.

    Raises:
        NotFound: Es gibt keinen Post mit dieser Id.
        Forbidden: Der Post gehoert einem anderen.
        Conflict: Der Thread ist geschlossen; dann loescht nur noch delete_post.
    """
    with transaction.atomic():
        _locked_own_post_in_open_thread(post_id, author_id).delete()
    logger.info("Post %d vom Autor geloescht.", post_id)


def delete_post(post_id: int) -> None:
    """Loescht einen beliebigen Post, auch in einem geschlossenen Thread; nur fuer Forum-Admins.

    Args:
        post_id: Id des Posts.

    Raises:
        NotFound: Es gibt keinen Post mit dieser Id.
    """
    deleted: int
    deleted, _ = Post.objects.filter(id=post_id).delete()
    if not deleted:
        raise _not_found()
    logger.info("Post %d von einem Admin geloescht.", post_id)


def _thread_id_of(post_id: int) -> int:
    thread_id: int | None = Post.objects.filter(id=post_id).values_list("thread_id", flat=True).first()
    if thread_id is None:
        raise _not_found()
    return thread_id


def _locked_own_post_in_open_thread(post_id: int, author_id: int) -> Post:
    # Erst der Thread, dann der Post: die Sperrreihenfolge im Forum.
    thread: Thread = locked_thread(_thread_id_of(post_id))
    post: Post | None = Post.objects.select_for_update().filter(id=post_id).first()
    if post is None:
        raise _not_found()
    if post.author_id != author_id:
        raise Forbidden("Das darf nur der Autor des Posts.")
    check_open(thread)
    return post


def _document(post: Post, reader_id: int) -> PostDocument:
    return {
        "id": post.id,
        "content": post.content,
        "author_name": post.author.name,
        "is_author": post.author_id == reader_id,
        "created_at": post.created_at,
        "updated_at": post.updated_at,
    }


def _not_found() -> NotFound:
    return NotFound("Diesen Post gibt es nicht.")
