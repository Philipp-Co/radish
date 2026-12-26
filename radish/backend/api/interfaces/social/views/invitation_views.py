from django.db import transaction
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from api.domain.games.matchmaking import current_game
from api.domain.social import invitations
from api.interfaces.player.roles.has_player_role import HasPlayerRole
from api.interfaces.player.serializers.game_detail_serializer import GameDetailSerializer
from api.interfaces.player.views.request_player import request_player
from api.interfaces.social.identities import PlayerIdentity, identities, user_id_of
from api.interfaces.social.lobbies import MatchmakingLobbies
from api.interfaces.social.notices import notify_invitation
from api.interfaces.social.serializers.invitation_serializer import InvitationSerializer
from api.models import Player


class InvitationListView(APIView):
    """
    GET: wer den Spieler eingeladen hat (social.invitations.inviting_users); das
    Frontend pollt das. POST: laedt einen Spieler in eine neue Lobby ein
    (social.invitations.invite), weist ihn darauf hin und liefert deren Spiel.
    """

    permission_classes = [IsAuthenticated, HasPlayerRole]

    def get(self, request: Request) -> Response:
        sender_ids: list[int] = invitations.inviting_users(request_player(request).id)
        known: dict[int, PlayerIdentity] = identities(sender_ids)
        return Response({"invitations": [{"from": known[user_id]} for user_id in sender_ids if user_id in known]})

    def post(self, request: Request) -> Response:
        serializer: InvitationSerializer = InvitationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        player: Player = request_player(request)
        recipient_id: int = user_id_of(serializer.validated_data["identifier"])
        with transaction.atomic():
            invitations.invite(MatchmakingLobbies(), player.id, recipient_id)
            notify_invitation(player, recipient_id)
        return Response(_own_game(player), status=status.HTTP_201_CREATED)


class InvitationView(APIView):
    """DELETE: lehnt die Einladung dieses Spielers ab (social.invitations.decline)."""

    permission_classes = [IsAuthenticated, HasPlayerRole]

    def delete(self, request: Request, identifier: str) -> Response:
        invitations.decline(user_id_of(identifier), request_player(request).id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class InvitationAcceptView(APIView):
    """Nimmt die Einladung dieses Spielers an (social.invitations.accept) und liefert das Spiel."""

    permission_classes = [IsAuthenticated, HasPlayerRole]

    def post(self, request: Request, identifier: str) -> Response:
        player: Player = request_player(request)
        invitations.accept(MatchmakingLobbies(), user_id_of(identifier), player.id)
        return Response(_own_game(player))


def _own_game(player: Player) -> dict[str, object]:
    return GameDetailSerializer(current_game(player.user), context={"player": player}).data
