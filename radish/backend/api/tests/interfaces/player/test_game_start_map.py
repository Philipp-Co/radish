# Die Mock-Parameter setzen die @mock.patch-Dekoratoren der Klasse in jeden
# Test ein, auch dort, wo der Test sie nicht braucht.
# pylint: disable=unused-argument

from unittest import mock

from rest_framework import status

from api.models import Game, GameStatus
from api.tests.game_test_case import GameTestCase
from api.tests.helpers import TestResponse


@mock.patch("api.domain.servers.instance_client.start_game")
class GameStartMapTests(GameTestCase):
    """
    client_views.GameStartView: der Host nennt beim Start die Karte
    ({"map": "<name>"}). Sie wird geprueft, geht aber noch nicht an die
    Instanz (instance_client ist gemockt).
    """

    def setUp(self) -> None:
        super().setUp()
        self.game: Game = self.game_with_guest()

    def status_now(self) -> str:
        self.game.refresh_from_db()
        return self.game.status

    def test_start_mit_karte(self, start_game: mock.MagicMock) -> None:
        response: TestResponse = self.post_start()

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(self.status_now(), GameStatus.RUNNING)

    def test_start_braucht_eine_karte(self, start_game: mock.MagicMock) -> None:
        bodies: list[dict[str, object]] = [{}, {"map": None}]
        body: dict[str, object]
        for body in bodies:
            with self.subTest(body=body):
                response: TestResponse = self.post_start(body)
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertEqual(response.data["map"], ["Bitte eine Karte wählen."])
        self.assertEqual(self.status_now(), GameStatus.LOBBY)
        start_game.assert_not_called()

    def test_unbekannte_karte_wird_abgewiesen(self, start_game: mock.MagicMock) -> None:
        response: TestResponse = self.post_start({"map": "Steg"})

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data["map"], ["Die Karte „Steg“ gibt es nicht."])
        self.assertEqual(self.status_now(), GameStatus.LOBBY)
        start_game.assert_not_called()

    def test_karte_geht_noch_nicht_an_die_instanz(self, start_game: mock.MagicMock) -> None:
        self.post_start()

        # Die Instanz bekommt weiter nur das Spiel; die Karte reicht ein
        # spaeterer Schritt durch.
        start_game.assert_called_once_with(mock.ANY)
        self.assertEqual(start_game.call_args.args[0].pk, self.game.pk)
