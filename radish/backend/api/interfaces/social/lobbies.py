from api.domain.games.lobby import enter_lobby, open_private_lobby
from api.domain.players import players_by_id
from api.domain.social.lobby_gateway import LobbyGateway


class MatchmakingLobbies(LobbyGateway):
    """Die Lobbys des Matchmakings; die Id eines Users ist die seines Players, die einer Lobby die ihres Spiels."""

    def open(self, host_id: int) -> int:
        """Siehe LobbyGateway.open."""
        return open_private_lobby(players_by_id([host_id])[host_id]).id

    def join(self, lobby_id: int, guest_id: int) -> None:
        """Siehe LobbyGateway.join."""
        enter_lobby(players_by_id([guest_id])[guest_id], lobby_id)
