from api.tests.architecture.helpers import ArchitectureTestCase, importers_of

MAY_IMPORT: tuple[str, ...] = ("api.models.datenschutz", "api.domain.datenschutz", "api.domain.errors")
INTERFACES_MAY_IMPORT: tuple[str, ...] = (
    *MAY_IMPORT, "api.interfaces.datenschutz", "api.interfaces.admin.roles.has_admin_role"
)


class DatenschutzArchitectureTests(ArchitectureTestCase):
    """Die Grenzen der Datenschutzseite, in beide Richtungen, und ihre Schichten."""

    def test_datenschutz_kennt_kein_anderes_subsystem(self) -> None:
        """
        Der Datenschutz haengt an keiner anderen Komponente (ADR 6): aus api importiert
        er nur sich selbst und api.domain.errors, seine Interface-Schicht dazu
        HasAdminRole.
        """
        self.assert_imports_only("models/datenschutz", MAY_IMPORT)
        self.assert_imports_only("domain/datenschutz", MAY_IMPORT)
        self.assert_imports_only("interfaces/datenschutz", INTERFACES_MAY_IMPORT)

    def test_kein_subsystem_kennt_datenschutz(self) -> None:
        """
        Dieselbe Grenze von der anderen Seite (ADR 6): nur api.models (damit Django
        die Tabelle laedt) und die Routen importieren das Modul.
        """
        self.assertEqual(importers_of("datenschutz"), {"models/__init__.py", "interfaces/urls.py"})

    def test_datenschutz_haelt_die_schichten_ein(self) -> None:
        """Im Modul gelten dieselben Schichten wie in api (ADR 6), auch seine domain kennt kein HTTP."""
        self.assert_keeps_layers("datenschutz")
