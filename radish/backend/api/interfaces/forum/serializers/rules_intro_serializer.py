from rest_framework import serializers

from api.models.forum.rules_intro import RULES_INTRO_MAX_LENGTH


class RulesIntroSerializer(serializers.Serializer):
    """Eingabe fuer den Text der Regelseite; er darf leer sein, Leerzeichen am Rand fallen weg."""

    content = serializers.CharField(max_length=RULES_INTRO_MAX_LENGTH, allow_blank=True)
