from abc import ABC, abstractmethod


class LobbyGateway(ABC):
    """
    Die Lobbys, in die social einlaedt, ohne Spiele zu kennen; die Umsetzung
    reicht die Interface-Schicht herein (ADR 3).
    """

    @abstractmethod
    def open(self, host_id: int) -> int:
        """Eroeffnet eine Lobby fuer den Einladenden.

        Args:
            host_id: Id des Einladenden.

        Returns:
            Die Id der Lobby; sie wird nie fuer eine andere wiederverwendet.

        Raises:
            Conflict: Er ist schon in einem Spiel, oder es ist kein Platz fuer
                ein weiteres.
        """

    @abstractmethod
    def join(self, lobby_id: int, guest_id: int) -> None:
        """Setzt den Gast in genau diese Lobby.

        Args:
            lobby_id: Id der Lobby, wie open sie geliefert hat.
            guest_id: Id des Gastes.

        Raises:
            NotFound: Diese Lobby gibt es nicht mehr.
            Conflict: Der Gast ist schon in einem Spiel, oder der Platz ist belegt.
        """
