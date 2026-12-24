from django.contrib.auth.base_user import AbstractBaseUser
from rest_framework import status

from api.models import POINTS_LIMIT_CHOICES, Army, Game, GameServer, Player
from api.tests.game_test_case import GameTestCase
from api.tests.helpers import PLAYER_TOKEN, TestResponse, User, authenticate


class GameArmyTests(GameTestCase):
    """
    In der Lobby waehlt jeder eine eigene Armee mit mindestens einer Einheit, die
    hoechstens das Punktelimit des Spiels kostet (siehe
    domain/armies/usage.lock_army_for_game). Dazu die Matchmaking-Regel aus
    matchmaking.lock_player_outside_games: wer schon in einem Spiel ist, darf keinem
    weiteren beitreten -- auch nicht dem eigenen.

    Die Standard-Armee (army_payload: Anfuehrer + Soldat) kostet 36 Punkte.
    """

    def test_choose_army_as_host(self) -> None:
        self._open_lobby()

        response: TestResponse = self.choose_army()

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(response.data["points_limit"], 500)
        self.assertEqual(response.data["host_army_name"], "Erste Kompanie")
        game: Game = Game.objects.get(name="spiel")
        self.assertEqual(game.host_army, self.army)

    def test_create_game_needs_neither_points_limit_nor_army(self) -> None:
        response: TestResponse = self._open_lobby()

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertEqual(response.data["points_limit"], 500)
        self.assertIsNone(Game.objects.get(name="spiel").host_army)

    def test_choose_points_accepts_only_points_limit_choices(self) -> None:
        self._open_lobby()

        response: TestResponse = self.choose_points(600)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data["points_limit"], ["Erlaubt sind nur 500, 750, 1000 Punkte."])
        self.assertEqual(Game.objects.get(name="spiel").points_limit, 500)

    def test_choose_points_with_each_points_limit_choice(self) -> None:
        self._open_lobby()
        points_limit: int
        for points_limit in POINTS_LIMIT_CHOICES:
            with self.subTest(points_limit=points_limit):
                response: TestResponse = self.choose_points(points_limit)

                self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
                self.assertEqual(response.data["points_limit"], points_limit)

    def test_choose_army_rejects_army_over_limit(self) -> None:
        self._raise_army_cost_to(501)
        self._open_lobby()

        response: TestResponse = self.choose_army()

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIsNone(Game.objects.get(name="spiel").host_army)

    def test_army_exactly_at_limit_is_allowed(self) -> None:
        self._raise_army_cost_to(500)
        self._open_lobby()

        self.assertEqual(self.choose_army().status_code, status.HTTP_200_OK)

    def _open_lobby(self) -> TestResponse:
        """Erstellt ein Spiel, ohne danach Punkte und Armee zu waehlen (anders als create_game)."""
        return self.client.post("/api/client/game/", {"name": "spiel", "password": "geheim"}, format="json")

    def _enter_lobby(self, game: Game) -> None:
        """Tritt dem Spiel bei, ohne danach eine Armee zu waehlen (anders als join)."""
        self.client.post("/api/client/game/join/", {"name": game.name, "password": "geheim"}, format="json")

    def _raise_army_cost_to(self, total: int) -> None:
        """Verteuert den Anfuehrer, bis die Standard-Armee (36 Punkte) total kostet."""
        self.leader.cost += total - 36
        self.leader.save(update_fields=["cost"])

    def test_choose_army_rejects_foreign_army(self) -> None:
        other: Player = Player.objects.create(user=User.objects.create(username="other"))
        self._open_lobby()

        response: TestResponse = self.choose_army(self.army_for(other).id)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_choose_army_rejects_empty_army(self) -> None:
        empty: Army = self.army_for(self.player, name="Leer", units=[])
        self._open_lobby()

        response: TestResponse = self.choose_army(empty.id)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_choose_army_as_guest(self) -> None:
        game: Game = self.open_game()

        response: TestResponse = self.join(game)

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        game.refresh_from_db()
        self.assertEqual(game.second_player, self.player)
        self.assertEqual(game.second_player_army, self.army)

    def test_guest_cannot_choose_army_over_game_limit(self) -> None:
        game: Game = self.open_game(points_limit=30)
        self._enter_lobby(game)

        response: TestResponse = self.choose_army()

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        game.refresh_from_db()
        self.assertIsNone(game.second_player_army_id)

    def test_guest_cannot_choose_foreign_army(self) -> None:
        game: Game = self.open_game()
        self._enter_lobby(game)

        response: TestResponse = self.choose_army(game.host_army_id)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_host_cannot_join_own_game(self) -> None:
        self.create_game()
        game: Game = Game.objects.get(name="spiel")

        response: TestResponse = self.join(game)

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        game.refresh_from_db()
        self.assertIsNone(game.second_player_id)

    def test_second_player_cannot_join_a_second_game(self) -> None:
        game: Game = self.open_game()
        self.join(game)
        other_server: GameServer = GameServer.objects.create(name="server-b", address="10.0.0.2", port=7001)
        other_host: Player = Player.objects.create(user=User.objects.create(username="other-host"))
        other_game: Game = Game.objects.create(
            name="anderes", password="geheim", server=other_server, host=other_host,
            points_limit=100, host_army=self.army_for(other_host),
        )

        response: TestResponse = self.join(other_game)

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        other_game.refresh_from_db()
        self.assertIsNone(other_game.second_player_id)

    def test_second_player_takes_army_when_host_leaves(self) -> None:
        game: Game = self.open_game()
        self.join(game)
        host_user: AbstractBaseUser = game.host.user
        authenticate(self.client, host_user, PLAYER_TOKEN)

        response: TestResponse = self.client.post("/api/client/game/leave/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        game.refresh_from_db()
        self.assertEqual((game.host, game.host_army), (self.player, self.army))
        self.assertIsNone(game.second_player_army)

    def test_second_player_leaving_clears_army(self) -> None:
        game: Game = self.open_game()
        self.join(game)

        self.client.post("/api/client/game/leave/")

        game.refresh_from_db()
        self.assertIsNone(game.second_player_army)

    def test_army_in_game_cannot_be_changed_or_deleted(self) -> None:
        self.create_game()
        url: str = f"/api/client/armies/{self.army.id}/"

        response: TestResponse = self.client.put(url, self.army_payload(), format="json")
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)

        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertTrue(Army.objects.filter(pk=self.army.pk).exists())

    def test_army_is_free_again_after_game_ends(self) -> None:
        self.create_game()
        self.client.post("/api/client/game/leave/")

        response: TestResponse = self.client.delete(f"/api/client/armies/{self.army.id}/")

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
