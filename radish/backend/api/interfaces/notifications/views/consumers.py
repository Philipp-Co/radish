"""
Der WebSocket, ueber den ein Spieler seine Hinweise bekommt (Route
ws/notifications/, siehe api/interfaces/routing.py). Oeffnen meldet an, Schliessen
meldet ab. Je Hinweis geht ein Textframe mit JSON hinaus: sender, created_at
(ISO 8601) und payload. Eingehendes wird ignoriert.
"""

import asyncio
import logging
from collections.abc import Callable

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer

# Nur fuer Type Hints: Djangos Standard-User-Model (kein AUTH_USER_MODEL).
# pylint: disable-next=imported-auth-user
from django.contrib.auth.models import AnonymousUser, User
from rest_framework_simplejwt.tokens import Token

from api.interfaces.player.roles.has_player_role import has_player_role
from api.domain.notifications.notifications import (
    MAX_PER_READ,
    NotificationDocument,
    message_text,
    read_notifications,
)

logger = logging.getLogger(__name__)

# So lange wartet eine Verbindung, bis sie wieder nach Hinweisen sieht.
POLL_INTERVAL_SECONDS: float = 2
# Wie HTTP 500. Nicht 1011: autobahn (daphne) laesst nur 1000 und 3000 bis 4999 zu,
# die Verbindung bliebe sonst offen, aber stumm.
CLOSE_CODE_FAILED: int = 4500


class NotificationConsumer(AsyncWebsocketConsumer):
    """Stellt dem angemeldeten Spieler seine Hinweise zu, solange die Verbindung steht.

    Ohne gueltiges Token schliesst die Verbindung mit 4401, ohne die Rolle
    "Player" mit 4403, wie bei ws/echo/. Nach einem Fehler schliesst sie mit 4500;
    der Client darf neu verbinden.
    """

    def __init__(self, receiver_id_of: Callable[[User], int]) -> None:
        """Nimmt die Zuordnung vom User zum Empfaenger entgegen.

        Args:
            receiver_id_of: Liefert zu einem User die Id, unter der ihm Hinweise
                geschickt werden. Kommt von aussen, weil das Modul kein anderes
                Subsystem kennt; darf die Datenbank benutzen.
        """
        super().__init__()
        self._receiver_id_of: Callable[[User], int] = receiver_id_of
        # Die Referenz haelt die Task am Leben; asyncio duerfte sie sonst verwerfen.
        self._delivery: asyncio.Task[None] | None = None

    async def connect(self) -> None:
        """Prueft Token und Rolle und beginnt mit der Zustellung."""
        user: User | AnonymousUser = self.scope["user"]
        token: Token | None = self.scope.get("auth")
        if isinstance(user, AnonymousUser):
            await self.close(code=4401)
            return
        if not has_player_role(token):
            logger.warning("WebSocket fuer Hinweise ohne Rolle Player ueber radish-web abgelehnt: %s", user)
            await self.close(code=4403)
            return
        receiver: int = await database_sync_to_async(self._receiver_id_of)(user)
        await self.accept()
        self._delivery = asyncio.create_task(self._deliver(receiver))

    async def disconnect(self, code: int) -> None:
        """Beendet die Zustellung; was noch wartet, bleibt fuer die naechste Verbindung liegen."""
        if self._delivery is not None:
            self._delivery.cancel()

    async def _deliver(self, receiver: int) -> None:
        try:
            while True:
                if await self._send_next(receiver) < MAX_PER_READ:
                    await asyncio.sleep(POLL_INTERVAL_SECONDS)
        # Ohne das bliebe die Verbindung offen, aber stumm.
        # pylint: disable-next=broad-exception-caught
        except Exception:
            logger.exception("Zustellung der Hinweise an %d abgebrochen", receiver)
            await self.close(code=CLOSE_CODE_FAILED)

    async def _send_next(self, receiver: int) -> int:
        entries: list[NotificationDocument] = await database_sync_to_async(read_notifications)(receiver)
        entry: NotificationDocument
        for entry in entries:
            await self.send(text_data=message_text(entry))
        return len(entries)
