from api.tests.architecture.helpers import ArchitectureTestCase


class AuthArchitectureTests(ArchitectureTestCase):
    """Die Grenze der Anmeldung: sie dient allen Bereichen und kennt keinen."""

    def test_auth_uses_no_area(self) -> None:
        """Login, Token und Rollen duerfen alle Bereiche nutzen, auth selbst nutzt keinen."""
        self.assert_does_not_import(
            "api.interfaces.auth", ["api.interfaces.admin", "api.interfaces.player", "api.interfaces.servers"]
        )
