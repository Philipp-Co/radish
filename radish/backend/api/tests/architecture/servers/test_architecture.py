from api.tests.architecture.helpers import ArchitectureTestCase


class ServersArchitectureTests(ArchitectureTestCase):
    """Die Grenzen des Bereichs der Spielinstanzen zu den anderen Bereichen mit Rolle."""

    def test_servers_kennt_keinen_anderen_bereich(self) -> None:
        """Die Bereiche mit Rolle importieren einander nicht; was mehrere brauchen, gehoert nach domain/."""
        self.assert_does_not_import("api.interfaces.servers", ["api.interfaces.admin", "api.interfaces.player"])
