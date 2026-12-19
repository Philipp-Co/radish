from unittest import mock

from rest_framework import status

from api.interfaces.player.serializers.game_create_serializer import NAME_TAKEN, GameCreateSerializer
from api.models import Game, GameServer
from api.tests.game_test_case import GameTestCase
from api.tests.helpers import TestResponse


class GameNameTests(GameTestCase):
    """
    Game.name ist unique: ein vergebener Name ist ein Feldfehler (400), kein
    500 -- auch wenn zwei Anfragen ihn gleichzeitig wollen und erst der
    Constraint greift (siehe client_views.GameCreateView).

    open_game() legt ein Spiel "offen" eines anderen Spielers auf self.server
    an; fuer das eigene Spiel steht deshalb ein zweiter freier Server bereit.
    """

    def setUp(self) -> None:
        super().setUp()
        self.free_server: GameServer = GameServer.objects.create(
            name="server-b", address="10.0.0.2", port=7000, control_url="http://instanz-b:8000",
            instance_name="game-instance-2",
        )

    def test_vergebener_name_ist_feldfehler(self) -> None:
        self.open_game()

        response: TestResponse = self.create_game(name="offen")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data, {"name": [NAME_TAKEN]})
        self.assertEqual(Game.objects.count(), 1)
        self.free_server.refresh_from_db()
        self.assertFalse(self.free_server.is_occupied)

    def test_gleichzeitig_vergebener_name_gibt_den_server_frei(self) -> None:
        # Die Pruefung im Serializer ist schon vorbei, als das andere Spiel
        # entsteht: erst der Constraint beim Anlegen bemerkt den Konflikt.
        self.open_game()

        response: TestResponse
        validate: mock.MagicMock
        with mock.patch.object(
            GameCreateSerializer, "validate_name", side_effect=lambda value: value
        ) as validate:
            response = self.create_game(name="offen")

        validate.assert_called_once_with("offen")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data, {"name": [NAME_TAKEN]})
        self.assertEqual(Game.objects.count(), 1)
        self.free_server.refresh_from_db()
        self.assertFalse(self.free_server.is_occupied)

    def test_name_nach_dem_spiel_wieder_frei(self) -> None:
        game: Game = self.open_game()
        game.delete()

        response: TestResponse = self.create_game(name="offen")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)

    def test_zu_langer_name_ist_feldfehler(self) -> None:
        response: TestResponse = self.create_game(name="x" * 256)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("name", response.data)
        self.assertFalse(Game.objects.exists())
