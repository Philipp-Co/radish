from rest_framework.request import Request

from api.domain.forum.authors import AuthorIdentity
from api.interfaces.player.views.request_player import Player, request_player


def request_author(request: Request) -> AuthorIdentity:
    """Der anfragende Benutzer, wie ihn das Forum kennt.

    Er kommt allein aus dem Token. Auch wer nur "Admin-Forum" hat, bekommt dabei
    einen Player: dessen Id ist die des Autors.

    Args:
        request: Die Anfrage, nach IsAuthenticated.

    Returns:
        Id und Name des Players.
    """
    player: Player = request_player(request)
    return AuthorIdentity(player.id, player.name)
