from api.tests.architecture.helpers import ArchitectureTestCase


class AdminArchitectureTests(ArchitectureTestCase):
    """Die Grenzen des Adminbereichs zu den anderen Bereichen mit Rolle."""

    def test_admin_kennt_keinen_anderen_bereich(self) -> None:
        """Die Bereiche mit Rolle importieren einander nicht; was mehrere brauchen, gehoert nach domain/."""
        self.assert_does_not_import("api.interfaces.admin", ["api.interfaces.player", "api.interfaces.servers"])
