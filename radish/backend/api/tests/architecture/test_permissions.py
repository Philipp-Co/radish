"""
Rechte der Endpunkte als Tests: jede DRF-View unter api/ verlangt ein gueltiges
Token und die Rolle ihres URL-Bereichs (siehe CLAUDE.md, „Rollen sind
Keycloak-Realm-Rollen“). Ohne eigene permission_classes greift
DEFAULT_PERMISSION_CLASSES aus config/settings.py, also nur IsAuthenticated --
das genuegt hier nicht, die Rolle muss jede View selbst nennen.

Einzige Ausnahme ist api/public/ (ADR 4): dort liest jeder ohne Anmeldung, und
mehr als lesen kann dort niemand.

Ein neuer Bereich unter api/ braucht einen Eintrag in AREA_ROLES. Eine View
unter api/, die keine DRF-View ist, gibt es nicht: fuer sie griffen weder
Token-Pruefung noch Rollen -- auch das prueft der Test.
"""

from collections.abc import Callable, Iterator, Sequence

from django.test import SimpleTestCase
from django.urls import URLPattern, URLResolver, get_resolver
from rest_framework.permissions import AllowAny, BasePermission, IsAuthenticated
from rest_framework.settings import api_settings
from rest_framework.views import APIView

from api.interfaces.admin.roles.has_admin_role import HasAdminRole
from api.interfaces.player.roles.has_player_role import HasPlayerRole
from api.interfaces.servers.roles.has_server_role import HasServerRole

# Welche Rolle unter welchem Pfad verlangt wird.
AREA_ROLES: dict[str, type[BasePermission]] = {
    "api/client/": HasPlayerRole,
    "api/admin/": HasAdminRole,
    "api/servers/": HasServerRole,
}

# Der oeffentliche Lesebereich (ADR 4), der einzige ohne Rolle.
PUBLIC_AREA: str = "api/public/"
READING_METHODS: set[str] = {"get", "head", "options"}

# Djangos URL-Callbacks haben keine einheitliche Signatur.
ViewCallback = Callable[..., object]


def _routes(patterns: Sequence[URLPattern | URLResolver], prefix: str = "") -> Iterator[tuple[str, ViewCallback]]:
    """Alle Routen samt vollem Pfad (ohne fuehrendes "/") und Callback."""
    entry: URLPattern | URLResolver
    for entry in patterns:
        if isinstance(entry, URLResolver):
            yield from _routes(entry.url_patterns, prefix + str(entry.pattern))
        else:
            yield prefix + str(entry.pattern), entry.callback


def _drf_view(callback: ViewCallback) -> type[APIView] | None:
    """Die DRF-Klasse hinter einem Callback aus as_view(), sonst None."""
    view_class: object = getattr(callback, "view_class", None)
    if isinstance(view_class, type) and issubclass(view_class, APIView):
        return view_class
    return None


def _area(route: str) -> str | None:
    """Der Bereich aus AREA_ROLES, zu dem die Route gehoert."""
    area: str
    for area in AREA_ROLES:
        if route.startswith(area):
            return area
    return None


def _offered_methods(view: type[APIView]) -> set[str]:
    return {name for name in view.http_method_names if hasattr(view, name)}


class PermissionTests(SimpleTestCase):
    routes: list[tuple[str, ViewCallback]]

    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        cls.routes = list(_routes(get_resolver().url_patterns))

    def test_ohne_eigene_rechte_verlangt_eine_view_ein_token(self) -> None:
        self.assertEqual(list(api_settings.DEFAULT_PERMISSION_CLASSES), [IsAuthenticated])

    def test_jede_drf_view_verlangt_die_rolle_ihres_bereichs(self) -> None:
        checked: set[str] = set()
        route: str
        callback: ViewCallback
        for route, callback in self.routes:
            view: type[APIView] | None = _drf_view(callback)
            if view is None or route.startswith(PUBLIC_AREA):
                continue
            with self.subTest(route=route, view=view.__name__):
                area: str | None = _area(route)
                self.assertIsNotNone(area, "Route in keinem Bereich aus AREA_ROLES")
                if area is None:
                    continue
                checked.add(area)
                # Auch mit & oder | verknuepfte Permissions zaehlen dort; die Rolle
                # muss aber einzeln in der Liste stehen.
                permissions: list[object] = list(view.permission_classes)
                self.assertIn(IsAuthenticated, permissions)
                self.assertIn(AREA_ROLES[area], permissions)
        # Gegenprobe: der Test hat in jedem Bereich wirklich Views gefunden.
        self.assertEqual(checked, set(AREA_ROLES))

    def test_oeffentliche_views_lesen_nur(self) -> None:
        """
        Die Ausnahme von der Rollenpflicht darf kein Loch werden (ADR 4): eine
        View unter api/public/ prueft kein Token, sonst bekaeme ein Leser mit
        abgelaufenem Token 401, und sie bietet keine schreibende Methode an.
        """
        views: dict[str, type[APIView] | None] = {
            route: _drf_view(callback) for route, callback in self.routes if route.startswith(PUBLIC_AREA)
        }
        # Gegenprobe: der Test hat wirklich Views gefunden.
        self.assertTrue(views)
        route: str
        view: type[APIView] | None
        for route, view in views.items():
            with self.subTest(route=route):
                assert view is not None
                self.assertEqual(list(view.permission_classes), [AllowAny])
                self.assertEqual(list(view.authentication_classes), [])
                self.assertLessEqual(_offered_methods(view), READING_METHODS)

    def test_unter_api_nur_drf_views(self) -> None:
        plain: set[str] = {
            route for route, callback in self.routes if route.startswith("api/") and _drf_view(callback) is None
        }
        self.assertEqual(plain, set())
