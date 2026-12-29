from api.tests.architecture.helpers import ArchitectureTestCase

MAY_IMPORT: tuple[str, ...] = ("api.models.wanted", "api.domain.wanted", "api.domain.errors", "api.domain.caching")


class WantedArchitectureTests(ArchitectureTestCase):
    """Die Grenzen von "Radish sucht", in beide Richtungen."""

    def test_wanted_kennt_kein_anderes_subsystem(self) -> None:
        """
        "Radish sucht" haengt an keiner anderen Komponente: aus api importiert es
        nur sich selbst, api.domain.errors und api.domain.caching (ADR 12).
        """
        self.assert_imports_only("models/wanted", MAY_IMPORT)
        self.assert_imports_only("domain/wanted", MAY_IMPORT)

    def test_kein_subsystem_kennt_wanted(self) -> None:
        """Dieselbe Grenze von der anderen Seite: kein anderes Thema der domain importiert wanted."""
        self.assert_no_other_domain_imports("wanted")
