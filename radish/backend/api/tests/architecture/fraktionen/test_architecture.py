from api.tests.architecture.helpers import ArchitectureTestCase, importers_of

MAY_IMPORT: tuple[str, ...] = (
    "api.models.fraktionen",
    "api.domain.fraktionen",
    "api.domain.errors",
    "api.domain.images",
    "api.domain.caching",
)
# Nur sie kennt den Armeekatalog, und auch davon nur das Lesen.
INTERFACES_MAY_IMPORT: tuple[str, ...] = (
    *MAY_IMPORT,
    "api.interfaces.fraktionen",
    "api.domain.armies.catalog",
    "api.interfaces.auth.roles.realm_roles",
    "api.interfaces.player.roles.has_player_role",
)


class FraktionenArchitectureTests(ArchitectureTestCase):
    """Die Grenzen der Fraktionen, in beide Richtungen."""

    def test_fraktionen_kennt_kein_anderes_subsystem(self) -> None:
        """
        Tabelle und Ablaeufe haengen an keiner anderen Komponente (ADR 6): aus api
        importieren sie nur sich selbst und die gemeinsamen Bausteine api.domain.errors,
        api.domain.images (ADR 11) und api.domain.caching (ADR 12). Allein die
        Interface-Schicht liest dazu den Armeekatalog und fuehrt beides ueber die Namen
        zusammen.
        """
        self.assert_imports_only("models/fraktionen", MAY_IMPORT)
        self.assert_imports_only("domain/fraktionen", MAY_IMPORT)
        self.assert_imports_only("interfaces/fraktionen", INTERFACES_MAY_IMPORT)

    def test_kein_subsystem_kennt_fraktionen(self) -> None:
        """
        Dieselbe Grenze von der anderen Seite (ADR 6): nur api.models (damit Django
        die Tabelle laedt) und die Routen importieren die Fraktionen.
        """
        self.assertEqual(importers_of("fraktionen"), {"models/__init__.py", "interfaces/urls.py"})
