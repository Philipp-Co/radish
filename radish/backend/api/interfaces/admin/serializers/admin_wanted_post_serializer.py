from rest_framework import serializers

from api.models.wanted.wanted_post import WANTED_TEXT_MAX_LENGTH, WANTED_TITLE_MAX_LENGTH


class AdminWantedPostSerializer(serializers.Serializer):
    """Eingabe fuer einen Beitrag; Leerzeichen am Rand fallen weg, nur Leerzeichen gilt als leer."""

    title = serializers.CharField(max_length=WANTED_TITLE_MAX_LENGTH)
    text = serializers.CharField(max_length=WANTED_TEXT_MAX_LENGTH)
