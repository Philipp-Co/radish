"""
Die Fraktionen lesen, unter fraktionen/factions/: welche es gibt, und je Fraktion Text, Banner
und Arsenal. Mit der Rolle "Player" oder "Admin-Fluff" (HasFraktionenRole).
"""

from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from api.interfaces.fraktionen import presentation
from api.interfaces.fraktionen.roles.has_fraktionen_role import HasFraktionenRole


class FactionListView(APIView):
    """Listet alle Fraktionen mit ihrem Banner (presentation.faction_list)."""

    permission_classes = [IsAuthenticated, HasFraktionenRole]

    def get(self, request: Request) -> Response:
        return Response({"factions": presentation.faction_list()})


class FactionView(APIView):
    """Eine Fraktion mit Text, Banner und Arsenal (presentation.faction_page)."""

    permission_classes = [IsAuthenticated, HasFraktionenRole]

    def get(self, request: Request, name: str) -> Response:
        return Response(presentation.faction_page(name))
