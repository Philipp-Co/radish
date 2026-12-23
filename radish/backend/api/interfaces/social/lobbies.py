from api.domain.games.lobby import enter_lobby, open_private_lobby
from api.domain.players import players_by_id
from api.domain.social.lobby_gateway import LobbyGateway
from api.models import Player


class MatchmakingLobbies(LobbyGateway):
    """Die Lobbys des Matchmakings; die Id eines Users ist die seines Players."""

    def open(self, host_id: int) -> None:
        """Siehe LobbyGateway.open."""
        open_private_lobby(players_by_id([host_id])[host_id])

    def join(self, host_id: int, guest_id: int) -> None:
        """Siehe LobbyGateway.join."""
        players: dict[int, Player] = players_by_id([host_id, guest_id])
        enter_lobby(players[guest_id], players[host_id])
