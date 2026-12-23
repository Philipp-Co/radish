from django.db.models import BigIntegerField
from rest_framework import serializers


class ChatPageSerializer(serializers.Serializer):
    """Eingabe beim Blaettern im Chat (Query-Parameter): "before" ist die Id der aeltesten schon geladenen Nachricht."""

    before = serializers.IntegerField(
        required=False, default=None, min_value=1, max_value=BigIntegerField.MAX_BIGINT
    )
