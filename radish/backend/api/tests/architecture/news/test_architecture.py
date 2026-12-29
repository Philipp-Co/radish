from api.tests.architecture.helpers import ArchitectureTestCase, importers_of

MAY_IMPORT: tuple[str, ...] = ("api.models.news", "api.domain.news", "api.domain.errors", "api.domain.caching")
INTERFACES_MAY_IMPORT: tuple[str, ...] = (
    *MAY_IMPORT, "api.interfaces.news", "api.interfaces.admin.roles.has_admin_role"
)


class NewsArchitectureTests(ArchitectureTestCase):
    """Die Grenzen der News, in beide Richtungen, und ihre Schichten."""

    def test_news_kennt_kein_anderes_subsystem(self) -> None:
        """
        Die News haengen an keiner anderen Komponente (ADR 6): aus api importieren
        sie nur sich selbst, api.domain.errors und api.domain.caching (ADR 12), ihre
        Interface-Schicht dazu HasAdminRole.
        """
        self.assert_imports_only("models/news", MAY_IMPORT)
        self.assert_imports_only("domain/news", MAY_IMPORT)
        self.assert_imports_only("interfaces/news", INTERFACES_MAY_IMPORT)

    def test_kein_subsystem_kennt_news(self) -> None:
        """
        Dieselbe Grenze von der anderen Seite (ADR 6): nur api.models (damit Django
        die Tabelle laedt) und die Routen importieren das Modul.
        """
        self.assertEqual(importers_of("news"), {"models/__init__.py", "interfaces/urls.py"})

    def test_news_haelt_die_schichten_ein(self) -> None:
        """Im Modul gelten dieselben Schichten wie in api (ADR 6), auch seine domain kennt kein HTTP."""
        self.assert_keeps_layers("news")
