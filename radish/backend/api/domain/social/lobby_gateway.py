from abc import ABC, abstractmethod


class LobbyGateway(ABC):
    """
    Die Lobbys, in die social einlaedt, ohne Spiele zu kennen; die Umsetzung
    reicht die Interface-Schicht herein (ADR 3).
    """

    @abstractmethod
    def open(self, host_id: int) -> None:
        """Eroeffnet eine Lobby fuer den Einladenden.

        Args:
            host_id: Id des Einladenden.

        Raises:
            Conflict: Er ist schon in einem Spiel, oder es ist kein Platz fuer
                ein weiteres.
        """

    @abstractmethod
    def join(self, host_id: int, guest_id: int) -> None:
        """Setzt den Gast in die offene Lobby des Einladenden.

        Args:
            host_id: Id des Einladenden.
            guest_id: Id des Gastes.

        Raises:
            NotFound: Der Einladende hat keine offene Lobby mehr.
            Conflict: Der Gast ist schon in einem Spiel, oder der Platz ist belegt.
        """
