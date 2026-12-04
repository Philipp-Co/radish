from rest_framework import serializers

from api.models import GameMap


class GameStartSerializer(serializers.Serializer):
    """
    Eingabe fuer den Spielstart (client_views.GameStartView): die Karte, auf
    der gespielt wird, ueber ihren Namen (GameMap.name, die Auswahl kommt aus
    client/maps/). validated_data["map"] ist die GameMap selbst.
    """

    map = serializers.SlugRelatedField(
        slug_field="name",
        queryset=GameMap.objects.all(),
        error_messages={
            "required": "Bitte eine Karte wählen.",
            "null": "Bitte eine Karte wählen.",
            "does_not_exist": "Die Karte „{value}“ gibt es nicht.",
        },
    )
