from rest_framework import serializers


class GameJoinSerializer(serializers.Serializer):
    """
    Eingabe fuer das Beitreten: welches Spiel (Name) und dessen Passwort.
    Wer beitritt, kommt wie bei GameCreateSerializer nicht mehr vom Client,
    sondern aus request.user (siehe client_views.GameJoinView). Seine Armee waehlt
    er danach in der Lobby (lobby_views.GameArmyView).
    """

    name = serializers.CharField()
    password = serializers.CharField()
