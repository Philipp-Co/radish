"""
Die WebSocket-Bruecke zwischen Browser und Spielserver (Route ws/echo/, siehe
config/asgi.py, api/interfaces/routing.py, api/interfaces/auth/middleware.py).

Wie die REST-Endpunkte unter api/client/ nur fuer die Rolle "Player": ohne
gueltiges Keycloak-Token (scope["user"] ist dann AnonymousUser) schliesst
connect() mit 4401, ohne die Rolle im Token (scope["auth"]) mit 4403.

Oeffnet beim Verbindungsaufbau ein UDP-Socket zum Spielserver des
aktuellen Spiels (siehe _get_current_game/_UdpProtocol unten) und
reicht Daten in beide Richtungen weiter: eingehende UDP-Datagramme ueber
eine Queue an den WebSocket-Client (_UdpProtocol, _forward_loop), eingehende
WebSocket-Nachrichten an den Spielserver (receive() unten). Schickt
ausserdem alle 10s einen Text-Ping an den Client (_ping_loop unten) --
bewusst als text_data statt bytes_data, damit der Client Ping-Nachrichten
von den (binaeren) UDP-Spieldaten unterscheiden kann.

Eingehende WebSocket-Nachrichten sind durchgehend JSON mit einem "type"-
Feld (siehe frontend/src/app/core/game-socket.service.ts): receive()
unten entpackt sie und leitet beim Typ "command" die darin Base64-
kodierten Rohdaten an den Spielserver weiter -- davor den geheimen
Zucchini-Code und die Spieler-Id des angemeldeten Spielers (access.py).
Jeder andere Typ (z.B. der "ping"-Heartbeat des Clients) wird nur
geloggt, nicht weitergereicht.

Gleich nach dem Verbindungsaufbau bekommt der Client {"type": "identity"}
mit seiner oeffentlichen Spieler-Id -- den Code nie.

"""

import asyncio
from base64 import b64decode, b64encode
from collections.abc import Sequence
from datetime import datetime
from json import dumps, loads
import logging
from typing import Any

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer

# Nur fuer Type Hints: Djangos Standard-User-Model (kein AUTH_USER_MODEL).
# pylint: disable-next=imported-auth-user
from django.contrib.auth.models import AnonymousUser, User
from django.db.models import Q
from rest_framework_simplejwt.tokens import Token

from api.domain.servers import access
from api.interfaces.player.roles.has_player_role import has_player_role
from api.models import Game, GameServer, GameStatus, Player

logger = logging.getLogger(__name__)

PING_INTERVAL_SECONDS = 10


class _UdpProtocol(asyncio.DatagramProtocol):
    """
    Gegenstueck zu loop.create_datagram_endpoint() unten -- legt eingehende
    Datagramme in die Queue des Consumers; _forward_loop schickt sie von dort
    in derselben Reihenfolge an den WebSocket-Client.
    """

    def __init__(self, outbox: "asyncio.Queue[bytes]") -> None:
        self.outbox = outbox

    def connection_made(self, transport: asyncio.BaseTransport) -> None:
        # asyncio ruft connection_made als Initialisierung des Protokolls auf.
        # pylint: disable-next=attribute-defined-outside-init
        self.transport = transport

    # Any: genau die Signatur von asyncio.DatagramProtocol.datagram_received
    # in typeshed; enger waere eine Liskov-Verletzung.
    def datagram_received(self, data: bytes, addr: tuple[str | Any, int]) -> None:
        # datagram_received ist keine Coroutine -- send() dagegen schon. Statt
        # je Datagramm eine Task anzulegen (ohne Referenz kann asyncio sie
        # verwerfen, und die Reihenfolge waere nicht zugesagt), geht es in die
        # Queue; dieselbe Event-Loop bedient Protocol und Consumer, es braucht
        # also keine Thread-Uebergabe.
        logger.debug("Received data from %s: %s", addr, data)
        self.outbox.put_nowait(data)

    def error_received(self, exc: Exception) -> None:
        logger.error("UDP-Fehler: %s", exc)


def _command_payload(text_data: str) -> bytes | None:
    """
    Entpackt eine JSON-Nachricht des Clients. Liefert bei einer gueltigen
    "command"-Nachricht deren Base64-dekodierte Rohdaten, sonst None (der
    Grund ist dann schon geloggt).
    """
    try:
        message: object = loads(text_data)
    except (TypeError, ValueError):
        logger.warning("Nachricht ist kein gueltiges JSON: %r", text_data)
        return None

    if not isinstance(message, dict):
        logger.warning("Nachricht ist kein JSON-Objekt: %r", message)
        return None

    message_type: object = message.get("type")
    if message_type != "command":
        # Alles ausser "command" ist kein Spielprotokoll fuers UDP-
        # Backend -- z.B. der eigene "ping"-Heartbeat des Clients
        # (siehe game-socket.service.ts, startHeartbeat()). Nur zur
        # Kenntnisnahme geloggt, nicht an den Spielserver
        # weitergereicht, der koennte mit dem JSON nichts anfangen.
        logger.debug("Nachricht vom Client (%s): %s", message_type, message)
        return None

    try:
        return b64decode(message["data"])
    except (KeyError, TypeError, ValueError):
        logger.warning("'command'-Nachricht ohne gueltiges Base64-'data': %r", message)
        return None


def _auth_refusal(user: User | AnonymousUser, token: Token | None) -> int | None:
    """
    Der Close-Code, wenn die Anmeldung nicht reicht, sonst None. 4000-4999 sind
    laut RFC 6455 frei fuer Anwendungen; angelehnt an HTTP, damit der Client
    den Grund am Code unterscheiden kann:
    - 4401 (wie 401): kein gueltiges Keycloak-Token, der User (scope["user"])
      ist AnonymousUser.
    - 4403 (wie 403): angemeldet, aber ohne die Rolle "Player" im Token
      (scope["auth"], beides setzt auth/middleware.py) oder mit einem Token, das
      nicht von "radish-web" stammt -- etwa ein Admin oder ein Service-Account.
      Dieselbe Regel wie HasPlayerRole an den REST-Endpunkten.
    """
    if not user.is_authenticated:
        return 4401
    if not has_player_role(token):
        logger.warning("WebSocket ohne Rolle Player ueber radish-web abgelehnt: %s", user)
        return 4403
    return None


class EchoConsumer(AsyncWebsocketConsumer):
    async def connect(self) -> None:
        # Channels legt je Verbindung einen Consumer an; connect() ist dessen
        # Initialisierung. disconnect() prueft die Attribute per getattr, weil
        # connect() vorher abbrechen kann.
        # pylint: disable=attribute-defined-outside-init
        # self.scope["client"] ist der ASGI-Scope-Eintrag fuer den
        # TCP-Peer dieser Verbindung (siehe ASGI-Spezifikation:
        # "client": [host, port]) -- bei einem Reverse-Proxy davor waere
        # das dessen Adresse, nicht die des eigentlichen Browsers (dafuer
        # muesste stattdessen X-Forwarded-For aus self.scope["headers"]
        # ausgewertet werden, was hier noch nicht passiert). Geloggt, noch
        # bevor Auth/Player/Spiel geprueft sind, damit auch abgelehnte
        # Verbindungsversuche (4401/4403/4404/4409 unten) mit Adresse auftauchen.
        # daphne setzt eine Liste [host, port], die ASGI-Spezifikation nennt
        # ein Tupel -- beides eine Sequence.
        client_address: Sequence[str | int] | None = self.scope.get("client")
        logger.info("WebSocket-Verbindungsversuch von %s: %s", client_address, self.scope["user"])
        refusal: int | None = _auth_refusal(self.scope["user"], self.scope.get("auth"))
        if refusal is not None:
            await self.close(code=refusal)
            return

        self.player = await self._get_player()
        if self.player is None:
            # 4404, angelehnt an HTTP 404 (gleiche Idee wie 4401 oben) --
            # kein Player-Profil zu diesem User (domain/games/matchmaking.py:
            # leave_game behandelt das ebenfalls als
            # harten Fehlerfall statt stillschweigend einen Player
            # anzulegen -- ein frisch angelegter Player waere ohnehin
            # sofort in keinem Spiel).
            await self.close(code=4404)
            return

        game: Game | None = await self._get_current_game()
        if game is None:
            # 4409, angelehnt an HTTP 409 (domain/games/matchmaking.py:
            # leave_game meldet fuer "Spieler ist in
            # keinem Spiel" ebenfalls 409 statt 404 -- kein
            # Spiel zu haben ist kein fehlendes Objekt, sondern ein
            # Zustandskonflikt: ohne laufendes Spiel gibt es keine
            # Serveradresse, zu der dieser Consumer ueberhaupt ein
            # UDP-Socket oeffnen koennte.
            await self.close(code=4409)
            return

        # Der Code dieses Spielers, geheim (access.py). Ohne ihn liesse zucchini
        # keine Nachricht durch -- ein Spiel, das vor den Codes gestartet wurde,
        # hat keinen, und mit ihm ist dann nicht zu reden.
        zucchini_code: str = game.zucchini_code_for(self.player)
        if not zucchini_code:
            logger.warning("Spiel '%s' ohne Zugangscode fuer %s", game.name, self.player.identifier)
            await self.close(code=4409)
            return
        self.zucchini_code = zucchini_code

        server: GameServer = game.server
        loop: asyncio.AbstractEventLoop = asyncio.get_running_loop()
        # Datagramme, die vor accept() eintreffen, warten hier, bis
        # _forward_loop laeuft.
        self._outbox: asyncio.Queue[bytes] = asyncio.Queue()
        outbox: asyncio.Queue[bytes] = self._outbox
        self.transport, _ = await loop.create_datagram_endpoint(
            lambda: _UdpProtocol(outbox),
            remote_addr=(server.address, server.port),
        )

        await self.accept()

        # Die eigene, oeffentliche Spieler-Id (access.py) -- damit der Client
        # in den Ereignissen erkennt, was seins ist. Der Zucchini-Code
        # geht nicht mit: den kennt nur das Backend.
        await self.send(
            text_data=dumps({"type": "identity", "data": {"player_id": self.player.identifier}})
        )

        # Erst nach accept() starten: send() davor wuerde fehlschlagen,
        # weil die Verbindung noch nicht offen ist. Die Referenzen haelt
        # self._tasks bis disconnect() -- eine Task ohne Referenz darf asyncio
        # mitten im Lauf verwerfen.
        self._tasks: list[asyncio.Task[None]] = [
            asyncio.create_task(self._forward_loop()),
            asyncio.create_task(self._ping_loop()),
        ]

    async def _forward_loop(self) -> None:
        # Schickt die Datagramme des Spielservers der Reihe nach an den Client.
        # Wie _ping_loop: endet erst mit dem cancel() in disconnect().
        while True:
            data: bytes = await self._outbox.get()
            await self.send(text_data=dumps({"type": "event", "data": b64encode(data).decode()}))

    async def _ping_loop(self) -> None:
        # Laeuft als eigener Task neben receive()/disconnect(), siehe
        # disconnect() unten fuer das zugehoerige cancel(). asyncio.CancelledError
        # nicht abfangen: das ist genau das Signal, mit dem disconnect()
        # diese Schleife sauber beendet.
        while True:
            await asyncio.sleep(PING_INTERVAL_SECONDS)
            await self.send(text_data='{"type":"ping","data":{"time":"%s"}}' % (datetime.now().isoformat()))

    @database_sync_to_async
    def _get_player(self) -> Player | None:
        try:
            return Player.objects.get(user=self.scope["user"])
        except Player.DoesNotExist:
            return None

    @database_sync_to_async
    def _get_current_game(self) -> Game | None:
        # select_related("server"): server.address/port werden gleich
        # in connect() gebraucht -- ohne select_related waere das ein
        # zweiter, synchroner ORM-Zugriff ausserhalb dieser Methode (und
        # damit ausserhalb von database_sync_to_async).
        #
        # Nur RUNNING: in der Lobby hat die Instanz das Spiel noch nicht
        # aufgesetzt, die UDP-Bruecke haette niemanden zum Reden --
        # connect() schliesst dann wie ohne Spiel mit 4409.
        return (
            Game.objects.filter(Q(host=self.player) | Q(second_player=self.player))
            .filter(status=GameStatus.RUNNING)
            .select_related("server")
            .first()
        )

    async def receive(self, text_data: str | None = None, bytes_data: bytes | None = None) -> None:
        # Der Client schickt nach dem Umbau auf JSON-Nachrichten nur noch
        # text_data (siehe game-socket.service.ts, connect()/sendCommand());
        # bytes_data bliebe nur fuer eine aeltere Client-Version relevant
        # und wird deshalb nicht mehr interpretiert, nur geloggt.
        if text_data is None:
            logger.warning(
                "Nachricht ohne text_data verworfen (bytes_data=%r): %s", bytes_data, self.scope["user"]
            )
            return

        payload: bytes | None = _command_payload(text_data)
        if payload is None:
            return

        # sendto() statt send(): das ist die Methode des UDP-Transports
        # aus connect() (nicht zu verwechseln mit self.send(), das in die
        # andere Richtung, zum WebSocket-Client, schickt). Kein Ziel noetig,
        # weil der Transport mit remote_addr=(server.address, server.port)
        # erzeugt wurde -- er kennt sein Ziel also schon.
        #
        # Der Client schickt nur die NetUserRequest (protobuf/message.proto);
        # Code und Absender setzt das Backend davor (access.frame). So kommt
        # keine Nachricht durch, die nicht von hier stammt, und keine in einem
        # fremden Namen.
        self.transport.sendto(access.frame(self.zucchini_code, self.player.identifier, payload))

    async def disconnect(self, code: int) -> None:
        # Laeuft in beiden Faellen: wenn der Client die Verbindung beendet
        # UND wenn wir selbst vorher close() aufgerufen haben (z.B. der
        # 4401-Fall in connect() oben) -- code ist dann 4401 bzw. der
        # vom Client gesendete Code.
        #
        # Noch ohne Aufraeumarbeiten von Gruppen-State, weil dieser
        # Platzhalter keinen haelt (kein group_add in connect()). Sobald
        # echte Consumer mit Channels-Gruppen dazukommen (Lobby-/
        # Matchmaking-Status), gehoert hierhin group_discard(...) -- sonst
        # bleibt der Kanalname in der Gruppe haengen, obwohl niemand mehr
        # zuhoert.
        logger.info("disconnect: %s (code=%s)", self.scope["user"], code)
        task: asyncio.Task[None]
        for task in getattr(self, "_tasks", []):
            task.cancel()
        if getattr(self, "transport", None) is not None:
            self.transport.close()
