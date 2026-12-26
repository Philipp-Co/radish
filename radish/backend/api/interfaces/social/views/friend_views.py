from collections.abc import Callable

from django.db import transaction
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from api.domain.social import friends
from api.domain.social.friends import BefriendResult, FriendLists, FriendshipStatus
from api.interfaces.player.roles.has_player_role import HasPlayerRole
from api.interfaces.player.views.request_player import request_player
from api.interfaces.social.identities import PlayerIdentity, identities, user_id_of
from api.interfaces.social.notices import notify_friend_confirmed, notify_friend_request
from api.models import Player

NOTICES: dict[FriendshipStatus, Callable[[Player, int], None]] = {
    FriendshipStatus.REQUESTED: notify_friend_request,
    FriendshipStatus.FRIENDS: notify_friend_confirmed,
}


class FriendListView(APIView):
    """
    Freunde, Anfragen an den Spieler und von ihm sowie die von ihm Ignorierten,
    je nach Name sortiert (social.friends.friend_lists). Das Frontend pollt das.
    """

    permission_classes = [IsAuthenticated, HasPlayerRole]

    def get(self, request: Request) -> Response:
        lists: FriendLists = friends.friend_lists(request_player(request).id)
        known: dict[int, PlayerIdentity] = identities(lists.user_ids())
        return Response(
            {
                "friends": _by_name(known, lists.friends),
                "incoming": _by_name(known, lists.incoming),
                "outgoing": _by_name(known, lists.outgoing),
                "ignored": _by_name(known, lists.ignored),
            }
        )


class FriendView(APIView):
    """
    POST: eine Freundschaft anfragen oder bestaetigen (social.friends.befriend);
    der andere bekommt einen Hinweis, wenn sich dadurch etwas aendert.
    DELETE: loesen, ablehnen oder zurueckziehen (social.friends.end_friendship).
    """

    permission_classes = [IsAuthenticated, HasPlayerRole]

    def post(self, request: Request, identifier: str) -> Response:
        player: Player = request_player(request)
        other_id: int = user_id_of(identifier)
        with transaction.atomic():
            result: BefriendResult = friends.befriend(player.id, other_id)
            if result.changed:
                NOTICES[result.status](player, other_id)
        return Response({"status": result.status.value})

    def delete(self, request: Request, identifier: str) -> Response:
        friends.end_friendship(request_player(request).id, user_id_of(identifier))
        return Response(status=status.HTTP_204_NO_CONTENT)


def _by_name(known: dict[int, PlayerIdentity], user_ids: list[int]) -> list[PlayerIdentity]:
    return sorted((known[user_id] for user_id in user_ids if user_id in known), key=lambda entry: entry["name"])
