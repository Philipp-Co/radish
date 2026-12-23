from rest_framework import serializers


class GameCreateSerializer(serializers.Serializer):
    """
    Eingabe fuer das Erstellen eines Spiels: Name und Passwort. Wer der
    Ersteller ist, kommt nicht vom Client -- die View ermittelt den Player
    ueber das validierte Access-Token. Ob der Name frei ist, prueft
    matchmaking.create_game. Armee und Punktelimit waehlt man danach in der
    Lobby (lobby_views.py).
    """

    # max_length wie am Model (Game.name, Game.password): laengere Werte
    # liessen sonst erst die Datenbank scheitern.
    name = serializers.CharField(max_length=255)
    password = serializers.CharField(max_length=255)
