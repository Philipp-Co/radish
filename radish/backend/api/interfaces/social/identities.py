from collections.abc import Iterable
from typing import TypedDict

from api.domain.players import player_by_identifier, players_by_id
from api.models import Player


class PlayerIdentity(TypedDict):
    """Ein anderer Spieler, wie er ausgegeben wird: nur Kennung und Name, nie die interne Id."""

    identifier: str
    name: str


def user_id_of(identifier: str) -> int:
    """Uebersetzt die oeffentliche Kennung aus einer Anfrage in die Id, mit der social rechnet.

    Args:
        identifier: Oeffentliche Kennung eines Spielers.

    Returns:
        Die interne Id.

    Raises:
        NotFound: Es gibt keinen Spieler mit dieser Kennung.
    """
    return player_by_identifier(identifier).id


def identities(user_ids: Iterable[int]) -> dict[int, PlayerIdentity]:
    """Ergaenzt Kennung und Namen zu Ids aus social, in einer Abfrage.

    Args:
        user_ids: Interne Ids.

    Returns:
        Die Angaben zu jeder Id; fehlt der Spieler inzwischen, fehlt auch die Id.
    """
    players: dict[int, Player] = players_by_id(user_ids)
    return {
        user_id: {"identifier": player.identifier, "name": player.name} for user_id, player in players.items()
    }
