from rest_framework import serializers

from api.models import POINTS_LIMIT_CHOICES


class GameCreateSerializer(serializers.Serializer):
    """
    Eingabe fuer das Erstellen eines Spiels: Name und Passwort. Wer der
    Ersteller ist, kommt nicht mehr vom Client (kein player_identifier
    mehr) -- die View ermittelt den Player ueber request.user, also ueber
    das validierte Access-Token. server und host werden ebenfalls von der
    View zugewiesen/aufgeloest, nicht direkt vom Client gesetzt.
    """

    name = serializers.CharField()
    password = serializers.CharField()
    # Mit wie vielen Punkten gespielt wird -- nur einer der Werte aus
    # POINTS_LIMIT_CHOICES -- und die Armee des Erstellers, die dazu passen
    # muss (siehe client_views._army_for_game).
    points_limit = serializers.IntegerField()
    army_id = serializers.IntegerField()

    def validate_points_limit(self, value: int) -> int:
        """Laesst nur die Punktegrenzen aus POINTS_LIMIT_CHOICES zu."""
        if value not in POINTS_LIMIT_CHOICES:
            allowed: str = ", ".join(map(str, POINTS_LIMIT_CHOICES))
            raise serializers.ValidationError(f"Erlaubt sind nur {allowed} Punkte.")
        return value
