from rest_framework import status

from api.interfaces.player.serializers.army_write_serializer import ArmyWriteSerializer
from api.models import Army, Game, GameMap, GameServer, Player
from api.tests.army_test_case import ArmyTestCase
from api.tests.helpers import TestResponse, UnitPayload, User
from api.tests.map_helpers import save_furt


class GameTestCase(ArmyTestCase):
    """
    Ein Spieler (self.player) mit einer Armee und ein freier Server --
    Grundlage fuer die Tests rund um Spiele.
    """

    def setUp(self) -> None:
        super().setUp()
        self.player = Player.objects.create(user=self.user)
        self.army = self.army_for(self.player)
        self.server = GameServer.objects.create(
            name="server-a", address="10.0.0.1", port=7000, control_url="http://instanz:8000",
            instance_name="game-instance-1",
        )

    def army_for(
        self, player: Player, name: str = "Erste Kompanie", units: list[UnitPayload] | None = None
    ) -> Army:
        serializer: ArmyWriteSerializer = ArmyWriteSerializer(
            data=self.army_payload(units=units, name=name), context={"player": player}
        )
        serializer.is_valid(raise_exception=True)
        return serializer.save()

    def create_game(
        self, army_id: int | None = None, points_limit: int = 500, name: str = "spiel"
    ) -> TestResponse:
        """
        Erstellt ein Spiel und waehlt in der Lobby Punktelimit und Armee, ohne
        "army_id" self.army. Liefert die Antwort auf das Erstellen.
        """
        response: TestResponse = self.client.post(
            "/api/client/game/", {"name": name, "password": "geheim"}, format="json"
        )
        if response.status_code == status.HTTP_201_CREATED:
            self.assertEqual(self.choose_points(points_limit).status_code, status.HTTP_200_OK)
            self.assertEqual(self.choose_army(army_id).status_code, status.HTTP_200_OK)
        return response

    def choose_army(self, army_id: int | None = None) -> TestResponse:
        """Waehlt in der Lobby die Armee des angemeldeten Spielers, ohne "army_id" self.army."""
        return self.client.post(
            "/api/client/game/army/", {"army_id": army_id if army_id is not None else self.army.id}, format="json"
        )

    def choose_points(self, points_limit: int) -> TestResponse:
        """Waehlt in der Lobby das Punktelimit."""
        return self.client.post("/api/client/game/points/", {"points_limit": points_limit}, format="json")

    def post_start(self, body: dict[str, object] | None = None) -> TestResponse:
        """
        Startet das Spiel des angemeldeten Spielers -- ohne "body" auf der
        kleinen Karte aus map_helpers, die es dafuer erst bei Bedarf anlegt:
        sie steht auf Tile-Typen, die andere Tests loeschen wollen.
        """
        if body is None:
            body = {"map": self._start_map().name}
        return self.client.post("/api/client/game/start/", body, format="json")

    def _start_map(self) -> GameMap:
        existing: GameMap | None = GameMap.objects.filter(name="Furt").first()
        return existing if existing is not None else save_furt()

    def game_with_guest(self) -> Game:
        """Ein Spiel von self.player in der Lobby, mit einem zweiten Spieler samt Armee."""
        self.create_game()
        game: Game = Game.objects.get(name="spiel")
        guest: Player = Player.objects.create(user=User.objects.create(username="gast"))
        game.second_player = guest
        game.second_player_army = self.army_for(guest)
        game.save()
        return game

    def open_game(self, points_limit: int = 100) -> Game:
        """Ein Spiel eines anderen Spielers, dem self.user beitreten kann."""
        host: Player = Player.objects.create(user=User.objects.create(username="host-user"))
        self.server.is_occupied = True
        self.server.save(update_fields=["is_occupied"])
        return Game.objects.create(
            name="offen", password="geheim", server=self.server, host=host,
            points_limit=points_limit, host_army=self.army_for(host),
        )

    def join(self, game: Game, army_id: int | None = None) -> TestResponse:
        """Tritt dem Spiel bei und waehlt die Armee. Liefert die Antwort auf das Beitreten."""
        response: TestResponse = self.client.post(
            "/api/client/game/join/", {"name": game.name, "password": "geheim"}, format="json"
        )
        if response.status_code == status.HTTP_200_OK:
            self.assertEqual(self.choose_army(army_id).status_code, status.HTTP_200_OK)
        return response
