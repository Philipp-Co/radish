from rest_framework import serializers


class PlayerSearchSerializer(serializers.Serializer):
    """Eingabe der Spielersuche (Query-Parameter): der ganze Name."""

    name = serializers.CharField()
