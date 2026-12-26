from api.tests.architecture.helpers import ArchitectureTestCase

# Die Bereiche mit Rolle.
AREAS: tuple[str, ...] = ("api.interfaces.admin", "api.interfaces.player", "api.interfaces.servers")


class PublicArchitectureTests(ArchitectureTestCase):
    """Die Grenze zwischen dem oeffentlichen Lesebereich und den Bereichen mit Rolle."""

    def test_public_ist_unabhaengig(self) -> None:
        """
        Der oeffentliche Lesebereich (ADR 4) und die Bereiche mit Rolle
        importieren einander nicht; was beide brauchen, gehoert nach domain/.
        """
        area: str
        for area in AREAS:
            with self.subTest(area=area):
                self.assert_does_not_import("api.interfaces.public", [area])
                self.assert_does_not_import(area, ["api.interfaces.public"])
