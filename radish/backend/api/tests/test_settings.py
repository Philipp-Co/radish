import os
import subprocess
import sys

from django.conf import settings
from django.test import SimpleTestCase

# Laedt config/settings.py in einem eigenen Prozess -- die Settings dieses
# Testlaufs sind laengst geladen und laufen im Debug-Modus.
LOAD_SETTINGS: str = "import config.settings"


def _load_settings(**env: str) -> subprocess.CompletedProcess[str]:
    """Laedt die Settings ohne Debug-Modus und nur mit den Geheimnissen aus env."""
    environment: dict[str, str] = {
        name: value
        for name, value in os.environ.items()
        if name not in ("RADISH_SECRET_KEY", "RADISH_KEYCLOAK_CLIENT_SECRET")
    }
    environment.update(RADISH_DEBUG="0", **env)
    return subprocess.run(
        [sys.executable, "-c", LOAD_SETTINGS],
        cwd=settings.BASE_DIR, env=environment, capture_output=True, text=True, check=False,
    )


class ProductionSecretsTests(SimpleTestCase):
    """Ohne RADISH_DEBUG=1 startet das Backend nicht mit den bekannten Entwicklungswerten."""

    def test_mit_beiden_geheimnissen_laden_die_settings(self) -> None:
        result: subprocess.CompletedProcess[str] = _load_settings(
            RADISH_SECRET_KEY="geheim", RADISH_KEYCLOAK_CLIENT_SECRET="auch-geheim"
        )

        self.assertEqual(result.returncode, 0, result.stderr)

    def test_ohne_secret_key_bricht_es_ab(self) -> None:
        result: subprocess.CompletedProcess[str] = _load_settings(RADISH_KEYCLOAK_CLIENT_SECRET="auch-geheim")

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("RADISH_SECRET_KEY muss gesetzt sein", result.stderr)

    def test_ohne_client_secret_bricht_es_ab(self) -> None:
        result: subprocess.CompletedProcess[str] = _load_settings(RADISH_SECRET_KEY="geheim")

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("RADISH_KEYCLOAK_CLIENT_SECRET muss gesetzt sein", result.stderr)
