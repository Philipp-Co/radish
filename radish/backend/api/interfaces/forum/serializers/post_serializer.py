from rest_framework import serializers

from api.models.forum.post import POST_CONTENT_MAX_LENGTH


class PostSerializer(serializers.Serializer):
    """Eingabe fuer den Text eines Posts; Leerzeichen am Rand fallen weg, nur Leerzeichen gilt als leer."""

    content = serializers.CharField(max_length=POST_CONTENT_MAX_LENGTH)
