"""
Posts sperren, bevor sich an ihnen etwas aendert. Die Sperrreihenfolge im Forum
ist Autor, Topic, Thread, Post.
"""

from api.domain.errors import Forbidden, NotFound
from api.domain.forum.threads import check_open, locked_thread
from api.models.forum import Post, Thread


def locked_post(post_id: int) -> Post:
    """Laedt einen Post und sperrt ihn bis zum Ende der Transaktion.

    Args:
        post_id: Id des Posts.

    Returns:
        Der gesperrte Post; bis dahin aendert und loescht ihn kein anderer.

    Raises:
        NotFound: Es gibt keinen Post mit dieser Id.
    """
    post: Post | None = Post.objects.select_for_update().filter(id=post_id).first()
    if post is None:
        raise _not_found()
    return post


def locked_own_post_in_open_thread(post_id: int, author_id: int) -> Post:
    """Sperrt den Thread eines Posts, dann den Post, und prueft, dass der Autor ihn noch aendern darf.

    Args:
        post_id: Id des Posts.
        author_id: Wer aendern will.

    Returns:
        Der gesperrte Post; bis zum Ende der Transaktion bleibt sein Thread offen.

    Raises:
        NotFound: Es gibt keinen Post mit dieser Id.
        Forbidden: Der Post gehoert einem anderen.
        Conflict: Der Thread ist geschlossen.
    """
    thread: Thread = locked_thread(_thread_id_of(post_id))
    post: Post = locked_post(post_id)
    if post.author_id != author_id:
        raise Forbidden("Das darf nur der Autor des Posts.")
    check_open(thread)
    return post


def _thread_id_of(post_id: int) -> int:
    thread_id: int | None = Post.objects.filter(id=post_id).values_list("thread_id", flat=True).first()
    if thread_id is None:
        raise _not_found()
    return thread_id


def _not_found() -> NotFound:
    return NotFound("Diesen Post gibt es nicht.")
