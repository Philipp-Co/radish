from datetime import datetime
from typing import TypedDict

from django.db import transaction
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from api.domain.social import chat
from api.interfaces.player.roles.has_player_role import HasPlayerRole
from api.interfaces.player.views.request_player import request_player
from api.interfaces.social.identities import PlayerIdentity, identities, user_id_of
from api.interfaces.social.notices import notify_chat_message
from api.interfaces.social.serializers.chat_message_serializer import ChatMessageSerializer
from api.interfaces.social.serializers.chat_page_serializer import ChatPageSerializer
from api.models import Player
from api.models.social import ChatMessage


class ChatMessageDocument(TypedDict):
    """Eine Nachricht, wie sie ueberall ausgegeben wird; "sender" ist die oeffentliche Kennung."""

    id: int
    sender: str
    text: str
    sent_at: datetime


class ChatListView(APIView):
    """
    Die Gespraeche des Spielers mit ihrer letzten Nachricht, seitenweise mit
    "?before=" (social.chat.latest_per_partner).
    """

    permission_classes = [IsAuthenticated, HasPlayerRole]

    def get(self, request: Request) -> Response:
        before: int | None = _before(request)
        player: Player = request_player(request)
        latest: dict[int, ChatMessage] = chat.latest_per_partner(player.id, before)
        known: dict[int, PlayerIdentity] = identities([player.id, *latest])
        return Response(
            {
                "chats": [
                    {"player": known[partner_id], "last_message": _document(message, known)}
                    for partner_id, message in latest.items()
                    if partner_id in known
                ]
            }
        )


class ChatView(APIView):
    """
    Das Gespraech mit einem Spieler. GET: hoechstens 20 Nachrichten, die neueste
    zuerst, aeltere mit "?before=" (social.chat.messages_between); das Frontend
    pollt das. POST: eine Nachricht senden (social.chat.send)
    und den Empfaenger darauf hinweisen.
    """

    permission_classes = [IsAuthenticated, HasPlayerRole]

    def get(self, request: Request, identifier: str) -> Response:
        before: int | None = _before(request)
        user_id: int = request_player(request).id
        other_id: int = user_id_of(identifier)
        messages: list[ChatMessage] = chat.messages_between(user_id, other_id, before)
        known: dict[int, PlayerIdentity] = identities([user_id, other_id])
        return Response({"messages": [_document(message, known) for message in messages]})

    def post(self, request: Request, identifier: str) -> Response:
        serializer: ChatMessageSerializer = ChatMessageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        player: Player = request_player(request)
        recipient_id: int = user_id_of(identifier)
        with transaction.atomic():
            message: ChatMessage = chat.send(player.id, recipient_id, serializer.validated_data["text"])
            notify_chat_message(player, recipient_id)
        return Response(_document(message, identities([player.id])), status=status.HTTP_201_CREATED)


def _before(request: Request) -> int | None:
    serializer: ChatPageSerializer = ChatPageSerializer(data=request.query_params)
    serializer.is_valid(raise_exception=True)
    before: int | None = serializer.validated_data["before"]
    return before


def _document(message: ChatMessage, known: dict[int, PlayerIdentity]) -> ChatMessageDocument:
    return {
        "id": message.id,
        "sender": known[message.sender_id]["identifier"],
        "text": message.text,
        "sent_at": message.created_at,
    }
