from api.tests.architecture.helpers import ArchitectureTestCase, importers_of

MAY_IMPORT: tuple[str, ...] = ("api.models.lizenzen", "api.domain.lizenzen", "api.domain.errors")
INTERFACES_MAY_IMPORT: tuple[str, ...] = (
    *MAY_IMPORT, "api.interfaces.lizenzen", "api.interfaces.admin.roles.has_admin_role"
)


class LizenzenArchitectureTests(ArchitectureTestCase):
    """Die Grenzen der Lizenzen, in beide Richtungen, und ihre Schichten."""

    def test_lizenzen_kennt_kein_anderes_subsystem(self) -> None:
        """
        Die Lizenzen haengen an keiner anderen Komponente (ADR 6): aus api importieren
        sie nur sich selbst und api.domain.errors, ihre Interface-Schicht dazu
        HasAdminRole.
        """
        self.assert_imports_only("models/lizenzen", MAY_IMPORT)
        self.assert_imports_only("domain/lizenzen", MAY_IMPORT)
        self.assert_imports_only("interfaces/lizenzen", INTERFACES_MAY_IMPORT)

    def test_kein_subsystem_kennt_lizenzen(self) -> None:
        """
        Dieselbe Grenze von der anderen Seite (ADR 6): nur api.models (damit Django
        die Tabelle laedt) und die Routen importieren das Modul.
        """
        self.assertEqual(importers_of("lizenzen"), {"models/__init__.py", "interfaces/urls.py"})

    def test_lizenzen_haelt_die_schichten_ein(self) -> None:
        """Im Modul gelten dieselben Schichten wie in api (ADR 6), auch seine domain kennt kein HTTP."""
        self.assert_keeps_layers("lizenzen")
