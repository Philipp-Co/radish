"""
Die Schichten: models (Datenbankmodelle) <- domain (Geschaeftslogik) <-
interfaces (HTTP und WebSocket). Nach unten importieren ist erlaubt, nach oben
nicht. Das gilt fuer jedes Subsystem und gehoert deshalb keinem.
"""

from api.tests.architecture.helpers import API_DIR, LAYERS, ArchitectureTestCase, http_imports

# Was es neben den Schichten direkt unter api/ gibt.
OTHER_PACKAGES: tuple[str, ...] = ("management", "migrations", "tests")


class LayerTests(ArchitectureTestCase):
    """Die Regeln, die fuer jedes Subsystem gelten: die Schichten und wo die Pakete liegen."""

    def test_models_import_neither_domain_nor_interfaces(self) -> None:
        self.assert_does_not_import("api.models", ["api.domain", "api.interfaces"])

    def test_domain_does_not_import_interfaces(self) -> None:
        self.assert_does_not_import("api.domain", ["api.interfaces"])

    def test_domain_kennt_kein_http(self) -> None:
        self.assertEqual(http_imports(API_DIR / "domain"), set())

    def test_api_hat_nur_die_schichten(self) -> None:
        """
        Direkt unter api/ liegen nur die Schichten und was Django dort erwartet. Ein
        Subsystem gehoert nach api/<schicht>/<modul>/, nicht nach api/<modul>/ (ADR 6).
        """
        packages: set[str] = {init_file.parent.name for init_file in API_DIR.glob("*/__init__.py")}
        self.assertEqual(packages, {*LAYERS, *OTHER_PACKAGES})
