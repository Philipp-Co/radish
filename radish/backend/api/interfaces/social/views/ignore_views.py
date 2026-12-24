from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from api.domain.social import ignoring
from api.interfaces.player.roles.has_player_role import HasPlayerRole
from api.interfaces.player.views.request_player import request_player
from api.interfaces.social.identities import user_id_of


class IgnoreView(APIView):
    """POST: einen Spieler ignorieren (social.ignoring.ignore). DELETE: es wieder aufheben (stop_ignoring)."""

    permission_classes = [IsAuthenticated, HasPlayerRole]

    def post(self, request: Request, identifier: str) -> Response:
        ignoring.ignore(request_player(request).id, user_id_of(identifier))
        return Response(status=status.HTTP_204_NO_CONTENT)

    def delete(self, request: Request, identifier: str) -> Response:
        ignoring.stop_ignoring(request_player(request).id, user_id_of(identifier))
        return Response(status=status.HTTP_204_NO_CONTENT)
