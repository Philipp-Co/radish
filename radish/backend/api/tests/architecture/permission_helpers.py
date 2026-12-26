"""
Gemeinsames der Rechtetests: welche Views ein Subsystem unter api/ anbietet und
was sie verlangen. Jede DRF-View verlangt ein gueltiges Token und die Rolle ihres
URL-Bereichs. Ohne eigene permission_classes griffe nur IsAuthenticated
(DEFAULT_PERMISSION_CLASSES in config/settings.py) -- das genuegt nicht, die
Rolle muss jede View selbst nennen.

Einzige Ausnahme ist api/public/ (ADR 4): dort liest jeder ohne Anmeldung, und
mehr als lesen kann dort niemand.

Tests stehen hier keine: jedes Subsystem mit Views hat in seinem Verzeichnis
eine test_permissions.py, gemeinsam/test_routen.py prueft, dass keine fehlt.
"""

from collections.abc import Callable, Iterator, Sequence

from django.test import SimpleTestCase
from django.urls import URLPattern, URLResolver, get_resolver
from rest_framework.permissions import AllowAny, BasePermission, IsAuthenticated
from rest_framework.views import APIView

READING_METHODS: set[str] = {"get", "head", "options"}

# Djangos URL-Callbacks haben keine einheitliche Signatur.
ViewCallback = Callable[..., object]


def all_routes() -> list[tuple[str, ViewCallback]]:
    """Alle Routen des Backends: voller Pfad (ohne fuehrendes "/") und Callback."""
    return list(_routes(get_resolver().url_patterns))


def drf_view(callback: ViewCallback) -> type[APIView] | None:
    """Die DRF-Klasse hinter einem Callback aus as_view(), sonst None."""
    view_class: object = getattr(callback, "view_class", None)
    if isinstance(view_class, type) and issubclass(view_class, APIView):
        return view_class
    return None


def drf_views() -> list[tuple[str, type[APIView]]]:
    """Alle DRF-Views des Backends mit ihrer Route."""
    views: list[tuple[str, type[APIView] | None]] = [(route, drf_view(callback)) for route, callback in all_routes()]
    return [(route, view) for route, view in views if view is not None]


def subsystem_of(view: type[APIView]) -> str | None:
    """Das Subsystem, dem eine View gehoert.

    Args:
        view: Die Klasse der View.

    Returns:
        Der Ordner unter api/interfaces/, z.B. "news"; None fuer eine View von anderswo.
    """
    parts: list[str] = view.__module__.split(".")
    return parts[2] if parts[:2] == ["api", "interfaces"] and len(parts) > 3 else None


class PermissionTestCase(SimpleTestCase):
    """Basis der Rechtetests eines Subsystems."""

    def assert_areas(self, subsystem: str, areas: dict[str, type[BasePermission]]) -> None:
        """Prueft Bereich und Rechte jeder View eines Subsystems.

        Args:
            subsystem: Der Ordner unter api/interfaces/, z.B. "news".
            areas: Je URL-Bereich des Subsystems die verlangte Rolle, AllowAny fuer
                einen oeffentlichen. Passen mehrere auf eine Route, gilt der laengste.
                In jedem muss es eine View geben, ausserhalb keine.
        """
        checked: set[str] = set()
        route: str
        view: type[APIView]
        for route, view in drf_views():
            if subsystem_of(view) != subsystem:
                continue
            with self.subTest(route=route, view=view.__name__):
                area: str = max((area for area in areas if route.startswith(area)), key=len, default="")
                self.assertIn(area, areas, "Route in keinem Bereich des Subsystems")
                checked.add(area)
                self._assert_access(view, areas[area])
        # Gegenprobe: der Test hat in jedem Bereich wirklich Views gefunden.
        self.assertEqual(checked, set(areas))

    def _assert_access(self, view: type[APIView], role: type[BasePermission]) -> None:
        if role is AllowAny:
            self._assert_public(view)
            return
        # Auch mit & oder | verknuepfte Permissions zaehlen dort; die Rolle
        # muss aber einzeln in der Liste stehen.
        permissions: list[object] = list(view.permission_classes)
        self.assertIn(IsAuthenticated, permissions)
        self.assertIn(role, permissions)

    def _assert_public(self, view: type[APIView]) -> None:
        """
        Die Ausnahme von der Rollenpflicht darf kein Loch werden (ADR 4): eine
        oeffentliche View prueft kein Token, sonst bekaeme ein Leser mit
        abgelaufenem Token 401, und sie bietet keine schreibende Methode an.
        """
        self.assertEqual(list(view.permission_classes), [AllowAny])
        self.assertEqual(list(view.authentication_classes), [])
        offered: set[str] = {name for name in view.http_method_names if hasattr(view, name)}
        self.assertLessEqual(offered, READING_METHODS)


def _routes(patterns: Sequence[URLPattern | URLResolver], prefix: str = "") -> Iterator[tuple[str, ViewCallback]]:
    entry: URLPattern | URLResolver
    for entry in patterns:
        if isinstance(entry, URLResolver):
            yield from _routes(entry.url_patterns, prefix + str(entry.pattern))
        else:
            yield prefix + str(entry.pattern), entry.callback
