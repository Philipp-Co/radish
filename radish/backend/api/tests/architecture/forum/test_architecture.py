from api.tests.architecture.helpers import ArchitectureTestCase, importers_of

MAY_IMPORT: tuple[str, ...] = (
    "api.models.forum", "api.domain.forum", "api.domain.errors", "api.domain.images", "api.domain.caching"
)
# Seine Rollen und den Autor bestimmt es aus dem Token.
INTERFACES_MAY_IMPORT: tuple[str, ...] = (
    *MAY_IMPORT,
    "api.interfaces.forum",
    "api.interfaces.auth.roles.realm_roles",
    "api.interfaces.player.roles.has_player_role",
    "api.interfaces.player.views.request_player",
)


class ForumArchitectureTests(ArchitectureTestCase):
    """Die Grenzen des Forums, in beide Richtungen."""

    def test_forum_kennt_kein_anderes_subsystem(self) -> None:
        """
        Das Forum haengt an keiner anderen Komponente (ADR 6): aus api importiert es
        nur sich selbst und die gemeinsamen Bausteine api.domain.errors,
        api.domain.images (ADR 11) und api.domain.caching (ADR 12). Seine
        Interface-Schicht kennt dazu die Rolle "Player", die Rollenpruefung und
        request_player; daraus macht sie Id und Name, mehr erfaehrt das Forum von
        einem Benutzer nicht.
        """
        self.assert_imports_only("models/forum", MAY_IMPORT)
        self.assert_imports_only("domain/forum", MAY_IMPORT)
        self.assert_imports_only("interfaces/forum", INTERFACES_MAY_IMPORT)

    def test_kein_subsystem_kennt_forum(self) -> None:
        """
        Dieselbe Grenze von der anderen Seite (ADR 6): nur api.models (damit Django
        die Tabellen laedt) und die Routen importieren das Forum.
        """
        self.assertEqual(importers_of("forum"), {"models/__init__.py", "interfaces/urls.py"})
