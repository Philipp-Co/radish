from api.tests.architecture.helpers import ArchitectureTestCase


class ArmiesArchitectureTests(ArchitectureTestCase):
    """Die Grenzen der Katalogpflege zu den Bereichen mit eigener Rolle."""

    def test_armies_kennt_keinen_bereich(self) -> None:
        """Die Katalogpflege hat eine eigene Rolle (ADR 8) und haengt an keinem Bereich mit einer anderen."""
        self.assert_does_not_import(
            "api.interfaces.armies", ["api.interfaces.admin", "api.interfaces.player", "api.interfaces.servers"]
        )
