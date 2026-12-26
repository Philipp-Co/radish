from api.tests.architecture.helpers import ArchitectureTestCase


class PlayerArchitectureTests(ArchitectureTestCase):
    """Die Grenzen des Spielerbereichs zu den anderen Bereichen mit Rolle."""

    def test_player_kennt_keinen_anderen_bereich(self) -> None:
        """Die Bereiche mit Rolle importieren einander nicht; was mehrere brauchen, gehoert nach domain/."""
        self.assert_does_not_import("api.interfaces.player", ["api.interfaces.admin", "api.interfaces.servers"])
