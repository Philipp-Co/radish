import asyncio
import json
from datetime import timedelta
from unittest import mock

from channels.db import database_sync_to_async
from channels.routing import URLRouter
from channels.testing import WebsocketCommunicator

# Djangos Standard-User-Model (kein AUTH_USER_MODEL).
# pylint: disable-next=imported-auth-user
from django.contrib.auth.models import AnonymousUser, User
from django.test import TransactionTestCase

from api.interfaces.routing import websocket_urlpatterns
from api.models import Player
from api.domain.notifications import notifications
from api.domain.notifications.message import NotificationDocument
from api.tests.helpers import ADMIN_TOKEN, PLAYER_TOKEN, TestToken

HOUR: timedelta = timedelta(hours=1)
CONSUMERS: str = "api.interfaces.notifications.views.consumers"


class NotificationConsumerTests(TransactionTestCase):
    """
    Der WebSocket fuer Hinweise ueber seine echte Route: wer sich verbinden darf
    und was ankommt. TransactionTestCase, weil der Consumer die Datenbank aus
    einem anderen Thread liest.
    """

    def setUp(self) -> None:
        # Der erste User hat keinen Player: so unterscheiden sich User.id und Player.id.
        User.objects.create(username="ohne-player")
        self.user = User.objects.create(username="bert")
        self.player = Player.objects.create(user=self.user, name="bert")
        self.enterContext(mock.patch(f"{CONSUMERS}.POLL_INTERVAL_SECONDS", 0.01))

    def _communicator(self, user: User | AnonymousUser, token: TestToken | None) -> WebsocketCommunicator:
        communicator: WebsocketCommunicator = WebsocketCommunicator(
            URLRouter(websocket_urlpatterns), "/ws/notifications/"
        )
        communicator.scope["user"] = user
        communicator.scope["auth"] = token
        return communicator

    async def _connect(self) -> WebsocketCommunicator:
        communicator: WebsocketCommunicator = self._communicator(self.user, PLAYER_TOKEN)
        connected: bool
        connected, _ = await communicator.connect()
        self.assertTrue(connected)
        return communicator

    async def _notify(self, sender: str) -> None:
        await database_sync_to_async(notifications.notify)(sender, self.player.id, HOUR, "message", "Anna")

    async def test_wartende_und_neue_hinweise_kommen_als_json_an(self) -> None:
        self.assertNotEqual(self.user.id, self.player.id)
        await self._notify("vorher")
        communicator: WebsocketCommunicator = await self._connect()
        waiting: dict[str, str] = json.loads(await communicator.receive_from())
        await self._notify("nachher")
        new: dict[str, str] = json.loads(await communicator.receive_from())
        await communicator.disconnect()

        self.assertEqual(set(waiting), {"sender", "payload"})
        self.assertEqual(waiting["sender"], "vorher")
        # Der payload ist selbst ein Text mit JSON.
        self.assertEqual(
            json.loads(waiting["payload"]),
            {"events": [{"event": "message", "player": "Anna", "count": 1}], "omitted": 0},
        )
        self.assertEqual(new["sender"], "nachher")

    async def test_mehr_als_ein_stapel_kommt_ohne_wartezeit(self) -> None:
        number: int
        for number in range(11):
            await self._notify(str(number))

        with mock.patch(f"{CONSUMERS}.POLL_INTERVAL_SECONDS", 60):
            communicator: WebsocketCommunicator = await self._connect()
            received: list[str] = [json.loads(await communicator.receive_from())["sender"] for _ in range(11)]
            await communicator.disconnect()

        self.assertEqual(received, [str(number) for number in range(11)])

    async def test_nach_dem_trennen_bleiben_hinweise_liegen(self) -> None:
        communicator: WebsocketCommunicator = await self._connect()
        await communicator.disconnect()
        await self._notify("spaeter")
        await asyncio.sleep(0.1)

        left: list[NotificationDocument] = await database_sync_to_async(notifications.read_notifications)(
            self.player.id
        )
        self.assertEqual([entry["sender"] for entry in left], ["spaeter"])

    async def test_ohne_anmeldung_oder_rolle_keine_verbindung(self) -> None:
        user: User | AnonymousUser
        token: TestToken | None
        expected: int
        for user, token, expected in ((AnonymousUser(), None, 4401), (self.user, ADMIN_TOKEN, 4403)):
            with self.subTest(expected=expected):
                self.assertEqual(await self._communicator(user, token).connect(), (False, expected))

    async def test_nach_einem_fehler_schliesst_die_verbindung(self) -> None:
        with (
            mock.patch(f"{CONSUMERS}.read_notifications", side_effect=RuntimeError("Datenbank weg")),
            self.assertLogs(CONSUMERS, "ERROR"),
        ):
            communicator: WebsocketCommunicator = await self._connect()
            self.assertEqual(await communicator.receive_output(), {"type": "websocket.close", "code": 4500})
