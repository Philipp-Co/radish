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
from api.interfaces.social.serializers.chat_receipt_serializer import ChatReceiptSerializer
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
    Von wem Nachrichten auf den Spieler warten, je mit der neuesten
    (social.chat.latest_per_sender). Gilt nicht als Empfang.
    """

    permission_classes = [IsAuthenticated, HasPlayerRole]

    def get(self, request: Request) -> Response:
        latest: dict[int, ChatMessage] = chat.latest_per_sender(request_player(request).id)
        known: dict[int, PlayerIdentity] = identities(list(latest))
        return Response(
            {
                "chats": [
                    {"player": known[sender_id], "last_message": _document(message, known)}
                    for sender_id, message in latest.items()
                    if sender_id in known
                ]
            }
        )


class ChatView(APIView):
    """
    Nachrichten von und an einen Spieler. GET: was von ihm wartet, die aelteste
    zuerst (social.chat.waiting_from); es bleibt liegen, bis der Empfang bestaetigt
    ist (ChatReceivedView). POST: eine Nachricht senden (social.chat.send) und den
    Empfaenger darauf hinweisen.
    """

    permission_classes = [IsAuthenticated, HasPlayerRole]

    def get(self, request: Request, identifier: str) -> Response:
        sender_id: int = user_id_of(identifier)
        messages: list[ChatMessage] = chat.waiting_from(request_player(request).id, sender_id)
        known: dict[int, PlayerIdentity] = identities([sender_id])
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


class ChatReceivedView(APIView):
    """
    Bestaetigt, welche Nachrichten eines Spielers angekommen sind; sie werden
    geloescht (social.chat.remove_received).
    """

    permission_classes = [IsAuthenticated, HasPlayerRole]

    def post(self, request: Request, identifier: str) -> Response:
        serializer: ChatReceiptSerializer = ChatReceiptSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        chat.remove_received(request_player(request).id, user_id_of(identifier), serializer.validated_data["ids"])
        return Response(status=status.HTTP_204_NO_CONTENT)


def _document(message: ChatMessage, known: dict[int, PlayerIdentity]) -> ChatMessageDocument:
    return {
        "id": message.id,
        "sender": known[message.sender_id]["identifier"],
        "text": message.text,
        "sent_at": message.created_at,
    }
