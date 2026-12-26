from rest_framework import serializers

from api.models.forum.thread import (
    THREAD_CONTENT_MAX_LENGTH,
    THREAD_DESCRIPTION_MAX_LENGTH,
    THREAD_TITLE_MAX_LENGTH,
)


class ThreadSerializer(serializers.Serializer):
    """Eingabe fuer die Texte eines Threads; Leerzeichen am Rand fallen weg, nur Leerzeichen gilt als leer."""

    title = serializers.CharField(max_length=THREAD_TITLE_MAX_LENGTH)
    description = serializers.CharField(max_length=THREAD_DESCRIPTION_MAX_LENGTH)
    content = serializers.CharField(max_length=THREAD_CONTENT_MAX_LENGTH)
