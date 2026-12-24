from rest_framework import serializers

from api.news.models.news_entry import NEWS_TEXT_MAX_LENGTH, NEWS_TITLE_MAX_LENGTH


class NewsEntrySerializer(serializers.Serializer):
    """Eingabe fuer einen Eintrag; Leerzeichen am Rand fallen weg, nur Leerzeichen gilt als leer."""

    title = serializers.CharField(max_length=NEWS_TITLE_MAX_LENGTH)
    text = serializers.CharField(max_length=NEWS_TEXT_MAX_LENGTH)
    published_at = serializers.DateTimeField()
