"""
Was fuer die Routen aller Subsysteme gilt. Welche Rolle eine View verlangt,
prueft die test_permissions.py ihres Subsystems.
"""

from pathlib import Path

from django.test import SimpleTestCase
from rest_framework.permissions import IsAuthenticated
from rest_framework.settings import api_settings
from rest_framework.views import APIView

from api.tests.architecture.permission_helpers import all_routes, drf_view, drf_views, subsystem_of

ARCHITECTURE_DIR: Path = Path(__file__).resolve().parents[1]


class RouteTests(SimpleTestCase):
    """Was fuer jede Route gilt; so bleibt keine View ohne Rechtetest."""

    def test_ohne_eigene_rechte_verlangt_eine_view_ein_token(self) -> None:
        self.assertEqual(list(api_settings.DEFAULT_PERMISSION_CLASSES), [IsAuthenticated])

    def test_unter_api_nur_drf_views(self) -> None:
        """Fuer eine andere View griffen weder Token-Pruefung noch Rollen."""
        plain: set[str] = {
            route for route, callback in all_routes() if route.startswith("api/") and drf_view(callback) is None
        }
        self.assertEqual(plain, set())

    def test_jede_view_gehoert_zu_einem_rechtetest(self) -> None:
        """
        Die Rechte prueft jedes Subsystem selbst. Fehlt ihm die test_permissions.py,
        fiele eine View ohne Rolle sonst niemandem auf.
        """
        route: str
        view: type[APIView]
        for route, view in drf_views():
            with self.subTest(route=route, view=view.__name__):
                subsystem: str | None = subsystem_of(view)
                self.assertIsNotNone(subsystem, "View liegt nicht unter api/interfaces/<subsystem>/")
                self.assertTrue((ARCHITECTURE_DIR / str(subsystem) / "test_permissions.py").is_file())
