from api.models import Game, GameServer, Player
from api.tests.game_test_case import GameTestCase
from api.tests.helpers import TestResponse, User


class GameListTests(GameTestCase):
    """
    Liste der offenen Spiele fuer die Lobby-Auswahl: zeigt das Punktelimit,
    blaettert seitenweise (20 je Seite) und filtert nach dem Namen.
    """

    def test_game_list_shows_points_limit(self) -> None:
        self.open_game(points_limit=750)

        response: TestResponse = self.client.get("/api/client/games/")

        self.assertEqual(response.data["games"][0]["points_limit"], 750)

    def open_games(self, count: int) -> None:
        """count Lobby-Spiele fremder Spieler, je mit eigenem Server."""
        index: int
        server: GameServer
        host: Player
        for index in range(count):
            server = GameServer.objects.create(
                name=f"server-{index}", address="10.0.1.1", port=8000 + index, is_occupied=True,
            )
            host = Player.objects.create(user=User.objects.create(username=f"host-{index}"))
            Game.objects.create(
                name=f"spiel-{index:02d}", password="geheim", server=server, host=host,
                points_limit=100,
            )

    def test_game_list_is_paginated(self) -> None:
        self.open_games(25)

        first: TestResponse = self.client.get("/api/client/games/")
        second: TestResponse = self.client.get("/api/client/games/?page=2")

        self.assertEqual(len(first.data["games"]), 20)
        self.assertEqual(first.data["count"], 25)
        self.assertEqual(first.data["page"], 1)
        self.assertEqual(first.data["page_size"], 20)
        self.assertEqual(first.data["games"][0]["name"], "spiel-00")
        self.assertEqual([game["name"] for game in second.data["games"]],
                         [f"spiel-{index:02d}" for index in range(20, 25)])
        self.assertEqual(second.data["page"], 2)

    def test_game_list_clamps_invalid_page(self) -> None:
        self.open_games(3)

        too_large: TestResponse = self.client.get("/api/client/games/?page=9")
        garbage: TestResponse = self.client.get("/api/client/games/?page=abc")

        self.assertEqual(too_large.data["page"], 1)
        self.assertEqual(len(too_large.data["games"]), 3)
        self.assertEqual(garbage.data["page"], 1)

    def test_game_list_filters_by_name_across_pages(self) -> None:
        self.open_games(25)

        response: TestResponse = self.client.get("/api/client/games/?name=spiel-23")

        self.assertEqual([game["name"] for game in response.data["games"]], ["spiel-23"])
        self.assertEqual(response.data["count"], 1)
