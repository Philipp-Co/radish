from rest_framework import serializers

from api.models.fraktionen import ArticleKind
from api.models.fraktionen.article import ARTICLE_NAME_MAX_LENGTH, FACTION_TEXT_MAX_LENGTH


class ArticleSerializer(serializers.Serializer):
    """
    Eingabe fuer einen Artikel; Leerzeichen am Rand fallen weg. Ob ein Name noetig ist und
    wie lang der Text sein darf, haengt an der Art und wird in der domain geprueft.
    """

    kind = serializers.ChoiceField(choices=ArticleKind.choices)
    faction = serializers.CharField(max_length=ARTICLE_NAME_MAX_LENGTH)
    name = serializers.CharField(max_length=ARTICLE_NAME_MAX_LENGTH, allow_blank=True, default="")
    text = serializers.CharField(max_length=FACTION_TEXT_MAX_LENGTH, allow_blank=True, default="")
