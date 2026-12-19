from rest_framework import serializers

from api.models import POINTS_LIMIT_CHOICES


class GameCreateSerializer(serializers.Serializer):
    """
    Eingabe fuer das Erstellen eines Spiels: Name und Passwort. Wer der
    Ersteller ist, kommt nicht vom Client -- die View ermittelt den Player
    ueber das validierte Access-Token. Ob der Name frei ist, prueft
    matchmaking.create_game.
    """

    # max_length wie am Model (Game.name, Game.password): laengere Werte
    # liessen sonst erst die Datenbank scheitern.
    name = serializers.CharField(max_length=255)
    password = serializers.CharField(max_length=255)
    # Mit wie vielen Punkten gespielt wird -- nur einer der Werte aus
    # POINTS_LIMIT_CHOICES -- und die Armee des Erstellers, die dazu passen
    # muss (siehe domain/armies/usage.lock_army_for_game).
    points_limit = serializers.IntegerField()
    army_id = serializers.IntegerField()

    def validate_points_limit(self, value: int) -> int:
        """Laesst nur die Punktegrenzen aus POINTS_LIMIT_CHOICES zu."""
        if value not in POINTS_LIMIT_CHOICES:
            allowed: str = ", ".join(map(str, POINTS_LIMIT_CHOICES))
            raise serializers.ValidationError(f"Erlaubt sind nur {allowed} Punkte.")
        return value
