from api.tests.architecture.helpers import ArchitectureTestCase, importers_of

MAY_IMPORT: tuple[str, ...] = ("api.models.impressum", "api.domain.impressum", "api.domain.errors")
INTERFACES_MAY_IMPORT: tuple[str, ...] = (
    *MAY_IMPORT, "api.interfaces.impressum", "api.interfaces.admin.roles.has_admin_role"
)


class ImpressumArchitectureTests(ArchitectureTestCase):
    """Die Grenzen des Impressums, in beide Richtungen, und seine Schichten."""

    def test_impressum_kennt_kein_anderes_subsystem(self) -> None:
        """
        Das Impressum haengt an keiner anderen Komponente (ADR 6): aus api importiert
        es nur sich selbst und api.domain.errors, seine Interface-Schicht dazu
        HasAdminRole.
        """
        self.assert_imports_only("models/impressum", MAY_IMPORT)
        self.assert_imports_only("domain/impressum", MAY_IMPORT)
        self.assert_imports_only("interfaces/impressum", INTERFACES_MAY_IMPORT)

    def test_kein_subsystem_kennt_impressum(self) -> None:
        """
        Dieselbe Grenze von der anderen Seite (ADR 6): nur api.models (damit Django
        die Tabelle laedt) und die Routen importieren das Modul.
        """
        self.assertEqual(importers_of("impressum"), {"models/__init__.py", "interfaces/urls.py"})

    def test_impressum_haelt_die_schichten_ein(self) -> None:
        """Im Modul gelten dieselben Schichten wie in api (ADR 6), auch seine domain kennt kein HTTP."""
        self.assert_keeps_layers("impressum")
