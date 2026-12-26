from api.tests.architecture.helpers import API_DIR, ArchitectureTestCase, http_imports, importers_of

MAY_IMPORT: tuple[str, ...] = ("api.models.notifications", "api.domain.notifications", "api.domain.errors")
# Ihr WebSocket prueft die Rolle "Player".
INTERFACES_MAY_IMPORT: tuple[str, ...] = (
    *MAY_IMPORT, "api.interfaces.notifications", "api.interfaces.player.roles.has_player_role"
)


class NotificationsArchitectureTests(ArchitectureTestCase):
    """Die Grenzen der Notifications: wen sie kennen und wer sie verschicken darf."""

    def test_notifications_kennt_kein_anderes_subsystem(self) -> None:
        """
        Die Notifications haengen an keiner anderen Komponente: aus api importieren
        sie nur sich selbst und api.domain.errors, ihre Interface-Schicht dazu
        has_player_role.
        """
        self.assert_imports_only("models/notifications", MAY_IMPORT)
        self.assert_imports_only("domain/notifications", MAY_IMPORT)
        self.assert_imports_only("interfaces/notifications", INTERFACES_MAY_IMPORT)

    def test_nur_interfaces_verschicken_notifications(self) -> None:
        """
        Andere Subsysteme verschicken Hinweise nur aus ihrer Interface-Schicht, damit
        ihre domain unabhaengig bleibt.
        """
        importers: set[str] = importers_of("notifications")
        # Gegenprobe: der Test findet Importe, hier den der Route.
        self.assertIn("interfaces/routing.py", importers)
        # api.models laedt nur die Tabelle fuer Django.
        allowed: tuple[str, ...] = ("interfaces/", "models/__init__.py")
        self.assertEqual({name for name in importers if not name.startswith(allowed)}, set())

    def test_domain_der_notifications_kennt_kein_http(self) -> None:
        self.assertEqual(http_imports(API_DIR / "domain" / "notifications"), set())
