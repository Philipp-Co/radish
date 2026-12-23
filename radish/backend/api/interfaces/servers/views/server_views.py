"""
Endpunkte, um verfuegbare Server bekannt zu machen bzw. wieder zu entfernen.

Eigene Datei, getrennt von views.py: dort stehen die generischen
Platzhalter-Endpunkte (POST/SSE), hier alles rund um GameServer.
"""

import logging

from django.db import transaction
from django.db.models import QuerySet
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from api.domain.games.ending import end_started_game, remove_server
from api.domain.social import invitations
from api.interfaces.servers.roles.has_server_role import HasServerRole
from api.interfaces.servers.serializers.game_finished_serializer import GameFinishedData, GameFinishedSerializer
from api.interfaces.servers.serializers.game_server_serializer import GameServerSerializer
from api.models import Game, GameServer, GameStatus

logger = logging.getLogger(__name__)


class ServerView(APIView):
    """
    Macht einen Server bekannt (POST), listet alle bekannten Server auf
    (GET) und entfernt einen Server wieder (DELETE).

    Registrieren und Auflisten brauchen keinen Namen in der URL (Name
    steht im Body bzw. betrifft alle Eintraege), Entfernen identifiziert
    den Server ueber genau diesen Namen als URL-Parameter -- deshalb ist
    dieselbe Klasse unter zwei Pfaden eingehaengt (siehe urls.py):
    "servers/" fuer POST/GET, "servers/<name>/" fuer DELETE.

    Nur fuer den technischen Server-Account (HasServerRole, siehe
    has_server_role.py), nicht fuer Spieler-Clients: wer einen Server
    registriert, bestimmt, wohin das Backend beim Spielstart die geheimen
    Zucchini-Codes schickt (control_url) und wohin der WebSocket-Consumer
    UDP-Pakete leitet (address/port). Ein Spieler darf das weder setzen
    noch fremde Server loeschen (das loescht per CASCADE auch laufende
    Spiele), und die Antwort enthaelt Adresse, Port und Steuer-URL.
    Admins sehen die Server ueber admin_views.AdminServerListView.
    """

    permission_classes = [IsAuthenticated, HasServerRole]

    def get(self, request: Request, name: str | None = None) -> Response:
        """
        Liefert registrierte Server, inklusive Adresse, Port und
        Belegungsstatus (is_occupied).

        Ohne "name" (Pfad "servers/") alle Server als Liste. Die Klasse
        haengt aber auch unter "servers/<name>/" (siehe urls.py, wegen
        DELETE) -- ein GET dorthin liefert deshalb statt der Liste genau
        den einen Server mit diesem Namen (404, falls es ihn nicht gibt),
        anstatt mit einem TypeError auf den unerwarteten URL-Parameter
        zu reagieren.
        """
        serializer: GameServerSerializer
        if name is not None:
            try:
                server: GameServer = GameServer.objects.get(name=name)
            except GameServer.DoesNotExist:
                return Response(status=status.HTTP_404_NOT_FOUND)
            serializer = GameServerSerializer(server)
            return Response(serializer.data)

        servers: QuerySet[GameServer] = GameServer.objects.all().order_by("name")
        serializer = GameServerSerializer(servers, many=True)
        return Response({"servers": serializer.data})

    def post(self, request: Request) -> Response:
        """
        Macht einen Server bekannt: legt ihn mit Name, Adresse und Port an.

        Der Name muss eindeutig sein (siehe models.GameServer) -- ein
        Server mit bereits vergebenem Namen liefert 400 statt eines
        zweiten Eintrags.
        """
        serializer: GameServerSerializer = GameServerSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def delete(self, request: Request, name: str) -> Response:
        """
        Entfernt einen zuvor bekannt gemachten Server wieder, identifiziert
        ueber seinen Namen (nicht ueber die Datenbank-ID). Ein Spiel darauf
        verschwindet mit (ending.remove_server), ebenso die Einladung dorthin.
        """
        with transaction.atomic():
            game_id: int | None = remove_server(name)
            if game_id is not None:
                invitations.withdraw_for_lobby(game_id)
        return Response(status=status.HTTP_204_NO_CONTENT)



def _lock_running_game(server: GameServer) -> Game | None:
    """
    Sperrt das Spiel auf "server" und liefert es -- None, wenn dort keins
    laeuft oder es noch nicht gestartet ist. Erwartet eine Transaktion.
    """
    # Gesperrt wird nur das Game selbst: second_player ist nullable, und
    # FOR UPDATE geht nicht auf die Seite eines Outer Joins.
    game: Game | None = (
        Game.objects.select_for_update(of=("self",))
        .select_related("server", "host", "second_player")
        .filter(server=server)
        .first()
    )
    if game is None or game.status != GameStatus.RUNNING:
        return None
    return game


def _check_players(game: Game, data: GameFinishedData) -> Response | None:
    """
    Prueft, ob winner und loser die beiden Spieler des Spiels sind (bei einem
    Unentschieden gibt es nichts zu pruefen). Liefert die Fehler-Response
    oder None.
    """
    draw: bool = data["winner"] is None
    players: set[str] = {game.host.identifier}
    if game.second_player is not None:
        players.add(game.second_player.identifier)
    if not draw and {data["winner"], data["loser"]} != players:
        return Response(
            {"detail": "winner und loser muessen die beiden Spieler dieses Spiels sein."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    return None


def _log_result(game: Game, name: str, data: GameFinishedData) -> None:
    if data["winner"] is None:
        logger.info("Spiel '%s' auf %s vorbei: unentschieden", game.name, name)
    else:
        logger.info(
            "Spiel '%s' auf %s vorbei: gewonnen hat %s, verloren %s",
            game.name, name, data["winner"], data["loser"],
        )


class GameFinishedView(APIView):
    """
    Die Spielinstanz meldet, dass das Spiel auf ihr vorbei ist:

        POST /api/servers/<name>/game-finished/
        {"winner": "<Spieler-Id>", "loser": "<Spieler-Id>", "game-instance": "<name>"}

    Bei einem Unentschieden sind winner und loser beide null.

    Die Spieler-Ids sind Player.identifier -- dieselbe Kennung, mit der die
    Instanz die Spieler aus dem Spielstart kennt (instance_client
    .game_start_request). "game-instance" ist der Name des Servers und muss
    zu dem in der URL passen.

    Danach endet das Spiel wie beim Verlassen (domain/games/ending.end_started_game):
    das Game verschwindet, der Server wird frei, die Instanz verwirft das Spiel
    und die Zugangscodes. Das Ergebnis wird nicht aufbewahrt, nur ins Log
    geschrieben.

    Nur fuer den Service-Account der Game-Server (HasServerRole). Antworten:
    400 fuer einen ungueltigen Body, eine fremde Instanz im Body oder Ids, die
    nicht die beiden Spieler des Spiels sind; 404 fuer einen unbekannten
    Server; 409, wenn auf ihm kein gestartetes Spiel laeuft -- auch fuer eine
    zweite Meldung desselben Endes.
    """

    permission_classes = [IsAuthenticated, HasServerRole]

    def post(self, request: Request, name: str) -> Response:
        serializer: GameFinishedSerializer = GameFinishedSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data: GameFinishedData = serializer.validated_data

        if data["game-instance"] != name:
            return Response(
                {"game-instance": ["Passt nicht zum Server in der URL."]},
                status=status.HTTP_400_BAD_REQUEST,
            )

        with transaction.atomic():
            server: GameServer | None = GameServer.objects.select_for_update().filter(name=name).first()
            if server is None:
                return Response(status=status.HTTP_404_NOT_FOUND)

            game: Game | None = _lock_running_game(server)
            if game is None:
                return Response(
                    {"detail": "Auf diesem Server laeuft kein gestartetes Spiel."},
                    status=status.HTTP_409_CONFLICT,
                )

            error: Response | None = _check_players(game, data)
            if error is not None:
                return error

            _log_result(game, name, data)
            end_started_game(game)

        return Response({"status": "finished"})
