"""
Die Karten fuer den Adminbereich unter admin/maps/: anlegen, ganz ersetzen,
loeschen und lesen, angesprochen ueber ihren Namen (in der URL kodiert, z.B.
admin/maps/Lichtungen%20im%20Wald/). Nur mit der Rolle "Radish-Admin"
(HasAdminRole). Die Spieler lesen dieselben Karten unter client/maps/
(player/views/map_views.py); das Format steht in api/domain/maps/document.py.
"""

from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from api.domain.maps.document import map_document, map_names
from api.interfaces.admin.roles.has_admin_role import HasAdminRole
from api.interfaces.admin.serializers.admin_map_serializer import AdminMapSerializer
from api.models import GameMap


class AdminMapListView(APIView):
    """
    GET: die Namen aller Karten, alphabetisch, unter {"maps": [...]}. POST: legt
    eine Karte an (AdminMapSerializer) und liefert sie.
    """

    permission_classes = [IsAuthenticated, HasAdminRole]

    def get(self, request: Request) -> Response:
        return Response({"maps": map_names()})

    def post(self, request: Request) -> Response:
        serializer: AdminMapSerializer = AdminMapSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        game_map: GameMap = serializer.save()
        return Response(map_document(game_map), status=status.HTTP_201_CREATED)


class AdminMapDetailView(APIView):
    """
    Eine Karte: GET liefert sie, PUT ersetzt sie ganz -- Name, Groesse und
    jedes Feld; nach einer Umbenennung gilt nur noch der neue Name --, DELETE
    loescht sie samt ihren Feldern.
    """

    permission_classes = [IsAuthenticated, HasAdminRole]

    def get(self, request: Request, name: str) -> Response:
        return Response(map_document(get_object_or_404(GameMap, name=name)))

    def put(self, request: Request, name: str) -> Response:
        serializer: AdminMapSerializer = AdminMapSerializer(get_object_or_404(GameMap, name=name), data=request.data)
        serializer.is_valid(raise_exception=True)
        game_map: GameMap = serializer.save()
        return Response(map_document(game_map))

    def delete(self, request: Request, name: str) -> Response:
        get_object_or_404(GameMap, name=name).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
