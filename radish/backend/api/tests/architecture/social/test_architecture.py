from api.tests.architecture.helpers import ArchitectureTestCase

MAY_IMPORT: tuple[str, ...] = ("api.models.social", "api.domain.social", "api.domain.errors")


class SocialArchitectureTests(ArchitectureTestCase):
    """Die Grenzen des Freundesystems, in beide Richtungen."""

    def test_social_kennt_kein_anderes_subsystem(self) -> None:
        """
        social ist in sich abgeschlossen (ADR 3): aus api importiert es nur sich
        selbst und api.domain.errors. Was es sonst braucht, beschreibt es als
        abstrakte Klasse, die interfaces/social/ umsetzt.
        """
        self.assert_imports_only("models/social", MAY_IMPORT)
        self.assert_imports_only("domain/social", MAY_IMPORT)

    def test_kein_subsystem_kennt_social(self) -> None:
        """
        Dieselbe Grenze von der anderen Seite (ADR 3): kein anderes Thema der
        domain importiert social. Nur die Interface-Schicht kennt beide Seiten.
        """
        self.assert_no_other_domain_imports("social")
