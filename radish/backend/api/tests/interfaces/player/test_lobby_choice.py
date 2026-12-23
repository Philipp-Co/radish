from unittest import mock

from rest_framework import status

from api.domain.games import lobby
from api.models import Army, Game, GameStatus
from api.tests.game_test_case import GameTestCase
from api.tests.helpers import PLAYER_TOKEN, TestResponse, authenticate


@mock.patch("api.domain.servers.instance_client.start_game")
class LobbyChoiceTests(GameTestCase):
    """
    Armee und Punktelimit in der Lobby: wer was waehlen darf, wie lange, und was
    der Start danach verlangt. Welche Armee passt, prueft test_game_army.py.
    """

    def setUp(self) -> None:
        super().setUp()
        self.game: Game = self.game_with_guest()

    def as_guest(self) -> None:
        """Meldet den zweiten Spieler an."""
        assert self.game.second_player is not None
        authenticate(self.client, self.game.second_player.user, PLAYER_TOKEN)

    def test_neue_wahl_ersetzt_die_alte_und_gibt_sie_frei(self, _start_game: mock.MagicMock) -> None:
        second: Army = self.army_for(self.player, name="Zweite Kompanie")

        response: TestResponse = self.choose_army(second.id)

        self.assertEqual(response.data["host_army_name"], "Zweite Kompanie")
        deleted: TestResponse = self.client.delete(f"/api/client/armies/{self.army.id}/")
        self.assertEqual(deleted.status_code, status.HTTP_204_NO_CONTENT)

    def test_jeder_sieht_nur_die_id_der_eigenen_armee(self, _start_game: mock.MagicMock) -> None:
        as_host: TestResponse = self.client.get("/api/client/game/current/")
        self.as_guest()
        as_guest: TestResponse = self.client.get("/api/client/game/current/")

        self.assertEqual(as_host.data["game"]["own_army_id"], self.army.id)
        self.assertEqual(as_guest.data["game"]["own_army_id"], self.game.second_player_army_id)

    def test_nur_der_host_waehlt_das_punktelimit(self, _start_game: mock.MagicMock) -> None:
        self.as_guest()

        self.assertEqual(self.choose_points(750).status_code, status.HTTP_403_FORBIDDEN)

    def test_ausserhalb_der_lobby_ist_keine_wahl_moeglich(self, _start_game: mock.MagicMock) -> None:
        Game.objects.update(status=GameStatus.RUNNING)
        self.assertEqual(self.choose_army().status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(self.choose_points(750).status_code, status.HTTP_409_CONFLICT)

        Game.objects.all().delete()
        self.assertEqual(self.choose_army().status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(self.choose_points(750).status_code, status.HTTP_409_CONFLICT)

    def test_start_verlangt_beide_armeen(self, start_game: mock.MagicMock) -> None:
        Game.objects.update(second_player_army=None)

        response: TestResponse = self.post_start()

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(response.data, {"detail": "Es fehlt noch eine Armee."})
        start_game.assert_not_called()

    def test_gesenktes_limit_faellt_beim_start_auf(self, start_game: mock.MagicMock) -> None:
        self.choose_points(1000)
        # Beide Armeen haben denselben Anfuehrer und kosten jetzt ueber 500.
        self.leader.cost = 600
        self.leader.save(update_fields=["cost"])

        self.assertEqual(self.choose_points(500).status_code, status.HTTP_200_OK)
        response: TestResponse = self.post_start()

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertIn("erlaubt sind hoechstens 500", response.data["detail"])
        start_game.assert_not_called()

    def test_private_lobby_fehlt_in_der_liste(self, _start_game: mock.MagicMock) -> None:
        Game.objects.all().delete()
        self.server.is_occupied = False
        self.server.save(update_fields=["is_occupied"])

        private: Game = lobby.open_private_lobby(self.player)

        self.assertEqual(self.client.get("/api/client/games/").data["games"], [])
        self.assertEqual(self.client.get("/api/client/games/", {"name": private.name}).data["games"], [])
