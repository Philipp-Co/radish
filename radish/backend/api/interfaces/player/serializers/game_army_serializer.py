from rest_framework import serializers


class GameArmySerializer(serializers.Serializer):
    """Eingabe fuer die Wahl der Armee in der Lobby; ob sie passt, prueft games.lobby.choose_army."""

    army_id = serializers.IntegerField()
