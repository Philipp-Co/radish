"""
Wer im Forum schreibt. Das Forum kennt kein anderes Subsystem (ADR 6): von einem
Benutzer erfaehrt es nur Id und Name, die ihm die Interface-Schicht hereinreicht.
"""

from typing import NamedTuple

from api.models.forum import Author


class AuthorIdentity(NamedTuple):
    """Ein Benutzer, wie ihn das Forum von aussen kennt; id hat den Wert von Player.id."""

    id: int
    name: str


def saved_author(identity: AuthorIdentity) -> Author:
    """Liefert die Zeile zu einem Benutzer, legt sie an und zieht den Namen nach.

    Gehoert an den Anfang der Transaktion, die seinen Beitrag anlegt: die
    Sperrreihenfolge im Forum ist Autor, Topic, Thread, Post.

    Args:
        identity: Der Benutzer. Hat er einen neuen Namen, gilt der auch fuer
            seine alten Beitraege.

    Returns:
        Der gespeicherte Autor.
    """
    author: Author
    author, _ = Author.objects.get_or_create(id=identity.id, defaults={"name": identity.name})
    if author.name != identity.name:
        author.name = identity.name
        author.save(update_fields=["name"])
    return author
