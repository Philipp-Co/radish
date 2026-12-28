"""
Endpunkte fuer den Adminbereich des Frontends (siehe radish/frontend/src/app/
pages/games/admin/) -- getrennt von client_views.py (Spieler-Endpunkte) und
server_views.py (Registrierung durch den technischen Server-Account): hier
geht es ausschliesslich um menschliche Admins mit der Keycloak-Realm-Rolle
"Radish-Admin" (siehe has_admin_role.HasAdminRole) -- die Serverliste nur
lesend, die Werte der Tile-Typen unter admin/terrain/ auch schreibend. Den
Armeekatalog pflegt eine eigene Rolle (interfaces/armies/).
"""

from typing import Any

from django.db.models import QuerySet
from rest_framework import generics, status
from rest_framework.exceptions import APIException
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.serializers import BaseSerializer
from rest_framework.views import APIView

from api.interfaces.admin.roles.has_admin_role import HasAdminRole
from api.interfaces.admin.serializers.admin_game_server_serializer import AdminGameServerSerializer
from api.interfaces.admin.serializers.admin_terrain_type_serializer import (
    AdminTerrainTypeSerializer,
    terrain_for_admin,
)
from api.models import GameServer, TerrainType


class ConflictError(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_code = "conflict"


class AdminServerListView(APIView):
    """
    Listet alle aktuell angemeldeten Game-Server auf (siehe
    server_views.ServerView, das dieselben Server registriert/entfernt).

    Eigener Endpunkt statt Wiederverwendung von GET /api/servers/: Letzterer
    ist fuer den technischen Server-Account gedacht (nur IsAuthenticated,
    siehe dortigen Docstring) und bewusst nicht an eine Rolle geknuepft --
    hier soll stattdessen ausschliesslich "Radish-Admin" herankommen.
    """

    permission_classes = [IsAuthenticated, HasAdminRole]

    def get(self, request: Request) -> Response:
        servers: QuerySet[GameServer] = GameServer.objects.all().order_by("name")
        serializer: AdminGameServerSerializer = AdminGameServerSerializer(servers, many=True)
        return Response({"servers": serializer.data})


# ---------------------------------------------------------------------------
# Gelaende
# ---------------------------------------------------------------------------


class AdminTerrainTypeListView(generics.ListAPIView):
    """
    Alle Tile-Typen mit ihren Werten, in der Reihenfolge des Spiels, unter
    {"terrain": [...]}. Angelegt werden sie nur aus dem Dump
    seed.sql (siehe management/commands/seed.py) -- es gibt
    genau die, die das Spiel kennt, deshalb kein POST.
    """

    permission_classes = [IsAuthenticated, HasAdminRole]
    serializer_class = AdminTerrainTypeSerializer

    def get_queryset(self) -> QuerySet[TerrainType]:
        return terrain_for_admin()

    # Any: Signatur von ListModelMixin.list in den DRF-Stubs (URL-Parameter,
    # ungeprueft durchgereicht).
    def list(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        serializer: BaseSerializer[TerrainType] = self.get_serializer(self.get_queryset(), many=True)
        return Response({"terrain": serializer.data})


class AdminTerrainTypeDetailView(generics.RetrieveUpdateAPIView):
    """
    Ein Tile-Typ, angesprochen ueber seinen code (z.B. admin/terrain/forest/).
    Aendern ja, loeschen nein (siehe AdminTerrainTypeListView). Die Werte
    gelten ab dem naechsten Spielstart; laufende Spiele behalten ihre. Wie
    der Typ aussieht, aendern eigene Endpunkte (admin_terrain_views.py).
    """

    permission_classes = [IsAuthenticated, HasAdminRole]
    serializer_class = AdminTerrainTypeSerializer
    lookup_field = "code"

    def get_queryset(self) -> QuerySet[TerrainType]:
        return terrain_for_admin()
