import threading
import time

from django.db import connection, transaction
from rest_framework import status
from rest_framework.test import APIClient, APITransactionTestCase

from api.domain.social import chat, ignoring
from api.domain.social.users import ensure_users
from api.models import Player
from api.models.social import ChatMessage
from api.tests.helpers import PLAYER_TOKEN, TestResponse, User, authenticate

# So lange haelt der zweite Thread seine Sperren, siehe test_game_race.py.
HOLD_SECONDS: float = 0.5


class ChatRaceTests(APITransactionTestCase):
    """
    Anna schreibt Bert, waehrend eine andere Transaktion sein Postfach fuellt oder
    er sie ignoriert. Annas Nachricht muss warten und den neuen Stand sehen.
    """

    def setUp(self) -> None:
        self.anna: Player = Player.objects.create(user=User.objects.create(username="anna"))
        self.bert: Player = Player.objects.create(user=User.objects.create(username="bert"))
        self.carl: Player = Player.objects.create(user=User.objects.create(username="carl"))
        # Vorher angelegt: sonst wartet Anna schon auf das Anlegen der User, nicht erst auf die Sperre.
        ensure_users(self.anna.id, self.bert.id)
        self.locked: threading.Event = threading.Event()

    def _hold(self, ignores: bool) -> None:
        try:
            with transaction.atomic():
                if ignores:
                    ignoring.ignore(self.bert.id, self.anna.id)
                else:
                    chat.send(self.carl.id, self.bert.id, "von carl")
                self.locked.set()
                time.sleep(HOLD_SECONDS)
        finally:
            connection.close()

    def _send_while(self, ignores: bool) -> TestResponse:
        """Annas Nachricht, waehrend der zweite Thread seine Aenderung noch nicht bestaetigt hat."""
        first: threading.Thread = threading.Thread(target=self._hold, args=(ignores,))
        first.start()
        self.assertTrue(self.locked.wait(timeout=5))
        client: APIClient = APIClient()
        authenticate(client, self.anna.user, PLAYER_TOKEN)
        response: TestResponse = client.post(
            f"/api/client/chats/{self.bert.identifier}/", {"text": "von anna"}, format="json"
        )
        first.join()
        return response

    def test_zwei_absender_teilen_sich_den_letzten_platz_nicht(self) -> None:
        number: int
        for number in range(63):
            chat.send(self.carl.id, self.bert.id, str(number))

        response: TestResponse = self._send_while(ignores=False)

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT, response.data)
        self.assertEqual(ChatMessage.objects.count(), 64)

    def test_senden_waehrend_der_empfaenger_ignoriert(self) -> None:
        response: TestResponse = self._send_while(ignores=True)

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN, response.data)
        self.assertFalse(ChatMessage.objects.exists())
