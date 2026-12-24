import threading
import time
from collections.abc import Callable

from django.db import connection, transaction
from rest_framework import status
from rest_framework.test import APIClient, APITransactionTestCase

from api.domain.games import matchmaking
from api.domain.games.lobby import enter_lobby
from api.domain.social import invitations
from api.interfaces.social.lobbies import MatchmakingLobbies
from api.models import Game, GameServer, Player
from api.models.social import GameInvitation
from api.tests.helpers import PLAYER_TOKEN, TestResponse, User, authenticate

# So lange haelt der zweite Thread seine Sperren, siehe test_game_race.py.
HOLD_SECONDS: float = 0.5


class InvitationRaceTests(APITransactionTestCase):
    """
    Bert nimmt an, waehrend sich Annas Lobby aendert. Der zweite Thread spielt die
    erste Anfrage und haelt deren Sperren HOLD_SECONDS lang; die Annahme laeuft
    waehrenddessen ueber die API und muss warten.
    """

    def setUp(self) -> None:
        self.anna: Player = Player.objects.create(user=User.objects.create(username="anna"))
        self.bert: Player = Player.objects.create(user=User.objects.create(username="bert"))
        GameServer.objects.create(name="server-a", address="10.0.0.1", port=7000)
        invitations.invite(MatchmakingLobbies(), self.anna.id, self.bert.id)

    def _accept_while(self, work: Callable[[], object]) -> TestResponse:
        """Berts Annahme, waehrend der zweite Thread work() getan, aber noch nicht bestaetigt hat."""
        locked: threading.Event = threading.Event()

        def first_request() -> None:
            try:
                with transaction.atomic():
                    work()
                    locked.set()
                    time.sleep(HOLD_SECONDS)
            finally:
                connection.close()

        first: threading.Thread = threading.Thread(target=first_request)
        first.start()
        self.assertTrue(locked.wait(timeout=5))
        client: APIClient = APIClient()
        authenticate(client, self.bert.user, PLAYER_TOKEN)
        response: TestResponse = client.post(f"/api/client/invitations/{self.anna.identifier}/accept/")
        first.join()
        return response

    def _leave(self) -> None:
        """Was LeaveGameView fuer Anna in ihrer Transaktion tut."""
        matchmaking.leave_game(self.anna.user)
        invitations.withdraw(self.anna.id)

    def test_annehmen_waehrend_der_host_verlaesst(self) -> None:
        response: TestResponse = self._accept_while(self._leave)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND, response.data)
        self.assertFalse(Game.objects.exists())
        self.assertFalse(GameServer.objects.get().is_occupied)

    def test_doppelt_annehmen_ergibt_einen_beitritt(self) -> None:
        game: Game = Game.objects.get()
        response: TestResponse = self._accept_while(lambda: enter_lobby(self.bert, game.id))

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT, response.data)
        self.assertEqual(Game.objects.get().second_player, self.bert)

    def test_annehmen_waehrend_die_einladung_verschwindet(self) -> None:
        response: TestResponse = self._accept_while(lambda: invitations.withdraw(self.anna.id))

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND, response.data)
        self.assertIsNone(Game.objects.get().second_player)
        self.assertFalse(GameInvitation.objects.exists())
