from rest_framework import serializers

from api.models.social.chat_message import CHAT_TEXT_MAX_LENGTH


class ChatMessageSerializer(serializers.Serializer):
    """Eingabe fuer eine Chatnachricht; Leerzeichen am Rand fallen weg, nur Leerzeichen gilt als leer."""

    text = serializers.CharField(max_length=CHAT_TEXT_MAX_LENGTH)
