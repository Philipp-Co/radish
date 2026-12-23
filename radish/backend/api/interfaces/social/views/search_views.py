from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from api.domain.social.search import find_user
from api.interfaces.player.roles.has_player_role import HasPlayerRole
from api.interfaces.player.views.request_player import request_player
from api.interfaces.social.identities import identities
from api.interfaces.social.search import PlayerSearch
from api.interfaces.social.serializers.player_search_serializer import PlayerSearchSerializer


class PlayerSearchView(APIView):
    """Findet einen anderen Spieler ueber seinen ganzen Namen, "?name=" (social.search.find_user)."""

    permission_classes = [IsAuthenticated, HasPlayerRole]

    def get(self, request: Request) -> Response:
        serializer: PlayerSearchSerializer = PlayerSearchSerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        found_id: int = find_user(PlayerSearch(), request_player(request).id, serializer.validated_data["name"])
        return Response(identities([found_id])[found_id])
