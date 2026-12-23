from rest_framework import serializers

from api.models import Game, Player


class GameDetailSerializer(serializers.ModelSerializer):
    """
    Antwort auf ein erstelltes/beigetretenes Spiel. Ohne password -- die
    muss der Client ohnehin schon kennen, es besteht kein Grund, sie in
    der Antwort zu wiederholen. Bewusst auch ohne den belegten Server:
    Adresse und Port eines GameServer sollen ueber diese Endpunkte nicht
    nach aussen dringen (die UDP-Bruecke zum Server laeuft ueber den
    WebSocket-Consumer, siehe consumers.EchoConsumer -- der Client braucht
    die Serveradresse dafuer nicht).

    host/second_player sind Player-Fremdschluessel -- nach aussen aber
    weiterhin einfach deren Kennung (identifier), keine verschachtelten
    Player-Objekte, da Player ohnehin nichts weiter als die Kennung traegt.
    """

    host_identifier: serializers.SlugRelatedField[Player] = serializers.SlugRelatedField(
        source="host", slug_field="identifier", read_only=True
    )
    second_player_identifier: serializers.SlugRelatedField[Player] = serializers.SlugRelatedField(
        source="second_player", slug_field="identifier", read_only=True
    )

    host_army_name = serializers.CharField(source="host_army.name", read_only=True)
    second_player_army_name = serializers.CharField(
        source="second_player_army.name", read_only=True
    )

    # Ob der anfragende Spieler (context["player"]) Host ist -- nur der darf
    # das Spiel aus der Lobby heraus starten (siehe client_views
    # .GameStartView). Ohne Player im Kontext False.
    is_host = serializers.SerializerMethodField()

    # Die Armee des anfragenden Spielers, damit die Lobby seine Wahl vorbelegen
    # kann. Die Id der gegnerischen Armee kommt bewusst nicht vor.
    own_army_id = serializers.SerializerMethodField()

    class Meta:
        model = Game
        fields = [
            "id",
            "name",
            "host_identifier",
            "second_player_identifier",
            "points_limit",
            "host_army_name",
            "second_player_army_name",
            "status",
            "is_host",
            "own_army_id",
        ]

    def get_is_host(self, obj: Game) -> bool:
        player: Player | None = self.context.get("player")
        return player is not None and obj.host_id == player.id

    def get_own_army_id(self, obj: Game) -> int | None:
        """Die Id der eigenen Armee; None ohne Wahl oder fuer jemanden ausserhalb des Spiels."""
        player: Player | None = self.context.get("player")
        if player is None:
            return None
        return {obj.host_id: obj.host_army_id, obj.second_player_id: obj.second_player_army_id}.get(player.id)
