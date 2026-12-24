# Nur fuer Type Hints: Djangos Standard-User-Model (kein AUTH_USER_MODEL).
# pylint: disable-next=imported-auth-user
from django.contrib.auth.models import User
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from api.domain.games import lobby
from api.domain.players import player_in
from api.interfaces.player.roles.has_player_role import HasPlayerRole
from api.interfaces.player.serializers.game_army_serializer import GameArmySerializer
from api.interfaces.player.serializers.game_detail_serializer import GameDetailSerializer
from api.interfaces.player.serializers.game_points_serializer import GamePointsSerializer
from api.interfaces.player.views.request_player import request_user
from api.models import Game


class GameArmyView(APIView):
    """Waehlt die eigene Armee in der Lobby, als Host wie als Gast (games.lobby.choose_army)."""

    permission_classes = [IsAuthenticated, HasPlayerRole]

    def post(self, request: Request) -> Response:
        serializer: GameArmySerializer = GameArmySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user: User = request_user(request)
        game: Game = lobby.choose_army(user, serializer.validated_data["army_id"])
        return Response(GameDetailSerializer(game, context={"player": player_in(game, user)}).data)


class GamePointsView(APIView):
    """Waehlt als Host das Punktelimit in der Lobby (games.lobby.choose_points_limit)."""

    permission_classes = [IsAuthenticated, HasPlayerRole]

    def post(self, request: Request) -> Response:
        serializer: GamePointsSerializer = GamePointsSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user: User = request_user(request)
        game: Game = lobby.choose_points_limit(user, serializer.validated_data["points_limit"])
        return Response(GameDetailSerializer(game, context={"player": player_in(game, user)}).data)
