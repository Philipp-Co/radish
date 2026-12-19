"""
Architekturregeln des Backends als Tests (PyTestArch, wie ArchUnit fuer Java):
welche Pakete welche importieren duerfen.

Schichten: models (Datenbankmodelle) <- domain (Geschaeftslogik) <- interfaces
(HTTP und WebSocket). Nach unten importieren ist erlaubt, nach oben nicht. In
interfaces/ sind die Bereiche admin, player und servers voneinander
unabhaengig; auth (Login, Token, Rollen) duerfen alle nutzen, auth selbst
nutzt keinen Bereich. Was mehrere Bereiche brauchen, gehoert nach domain/.
"""

from pathlib import Path

from django.test import SimpleTestCase
from pytestarch import EvaluableArchitecture, Rule, get_evaluable_architecture

# Das Paket api/ ist zugleich die Wurzel: so heissen die Module wie in den
# Importen ("api.domain..."), nicht nach dem Verzeichnis darueber.
API_DIR: Path = Path(__file__).resolve().parents[2]

AREAS: tuple[str, ...] = ("api.interfaces.admin", "api.interfaces.player", "api.interfaces.servers")


# Was die domain-Schicht nicht kennt: sie ist HTTP-frei, Fehler wirft sie als
# DomainError (domain/errors.py), die Antwort baut interfaces/exception_handler.py.
HTTP_MODULES: list[str] = ["rest_framework", "django.http"]


class ArchitectureTests(SimpleTestCase):
    evaluable: EvaluableArchitecture
    # Dieselbe Architektur samt fremder Bibliotheken, fuer Regeln ueber sie.
    with_external: EvaluableArchitecture

    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        cls.evaluable = get_evaluable_architecture(str(API_DIR), str(API_DIR), exclusions=("*migrations*",))
        cls.with_external = get_evaluable_architecture(
            str(API_DIR), str(API_DIR), exclusions=("*migrations*",), exclude_external_libraries=False
        )

    def assert_does_not_import(self, importer: str, importees: list[str]) -> None:
        """Kein Modul unter importer importiert eines unter importees."""
        (
            Rule()
            .modules_that().are_sub_modules_of(importer)
            .should_not().import_modules_that().are_sub_modules_of(importees)
            .assert_applies(self.evaluable)
        )

    def test_models_import_neither_domain_nor_interfaces(self) -> None:
        self.assert_does_not_import("api.models", ["api.domain", "api.interfaces"])

    def test_domain_does_not_import_interfaces(self) -> None:
        self.assert_does_not_import("api.domain", ["api.interfaces"])

    def test_interface_areas_are_independent(self) -> None:
        area: str
        for area in AREAS:
            with self.subTest(area=area):
                self.assert_does_not_import(area, [other for other in AREAS if other != area])

    def test_auth_uses_no_area(self) -> None:
        self.assert_does_not_import("api.interfaces.auth", list(AREAS))

    def test_domain_kennt_kein_http(self) -> None:
        (
            Rule()
            .modules_that().are_sub_modules_of("api.domain")
            .should_not().import_modules_that().are_sub_modules_of(HTTP_MODULES)
            .assert_applies(self.with_external)
        )
