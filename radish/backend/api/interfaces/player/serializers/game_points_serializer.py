from rest_framework import serializers

from api.models import POINTS_LIMIT_CHOICES


class GamePointsSerializer(serializers.Serializer):
    """Eingabe fuer die Wahl des Punktelimits in der Lobby (games.lobby.choose_points_limit)."""

    points_limit = serializers.IntegerField()

    def validate_points_limit(self, value: int) -> int:
        """Laesst nur die Punktegrenzen aus POINTS_LIMIT_CHOICES zu."""
        if value not in POINTS_LIMIT_CHOICES:
            allowed: str = ", ".join(map(str, POINTS_LIMIT_CHOICES))
            raise serializers.ValidationError(f"Erlaubt sind nur {allowed} Punkte.")
        return value
