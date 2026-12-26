from rest_framework import serializers

from api.models.forum.topic import TOPIC_DESCRIPTION_MAX_LENGTH, TOPIC_NAME_MAX_LENGTH


class TopicSerializer(serializers.Serializer):
    """Eingabe fuer ein Topic; Leerzeichen am Rand fallen weg, nur Leerzeichen gilt als leer."""

    name = serializers.CharField(max_length=TOPIC_NAME_MAX_LENGTH)
    description = serializers.CharField(max_length=TOPIC_DESCRIPTION_MAX_LENGTH)
