"""
Die Karten fuer die Spieler unter client/maps/, nur lesend: die Namen aller
Karten und eine Karte ueber ihren Namen (in der URL kodiert). Gepflegt werden
sie im Adminbereich (admin/views/admin_map_views.py); das Format steht in
api/domain/maps/document.py.
"""

from django.shortcuts import get_object_or_404
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from api.domain.maps.document import map_document, map_names
from api.interfaces.player.roles.has_player_role import HasPlayerRole
from api.models import GameMap


class MapListView(APIView):
    """Die Namen aller Karten, alphabetisch, unter {"maps": [...]}."""

    permission_classes = [IsAuthenticated, HasPlayerRole]

    def get(self, request: Request) -> Response:
        return Response({"maps": map_names()})


class MapDetailView(APIView):
    """Eine Karte mit Gelaende, Hoehen und Siegfeldern."""

    permission_classes = [IsAuthenticated, HasPlayerRole]

    def get(self, request: Request, name: str) -> Response:
        return Response(map_document(get_object_or_404(GameMap, name=name)))
