from django.db.models import BigIntegerField
from rest_framework import serializers

from api.domain.social.chat import MAX_WAITING


class ChatReceiptSerializer(serializers.Serializer):
    """Eingabe, mit der ein Empfaenger bestaetigt, welche Nachrichten (Ids) er bekommen hat."""

    ids = serializers.ListField(
        child=serializers.IntegerField(min_value=1, max_value=BigIntegerField.MAX_BIGINT),
        min_length=1,
        max_length=MAX_WAITING,
    )
