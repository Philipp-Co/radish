"""
Endpunkte fuer den Spielclient unter api/client/.

Ein Client kann hierueber ein Spiel erstellen, einem Spiel beitreten, es
als Host starten, es wieder verlassen, die offenen Spiele auflisten und sein
eigenes Spiel abfragen.

Die Regeln und Ablaeufe stehen in api/domain/games/matchmaking.py; die Views
lesen nur die Eingabe, bestimmen den Spieler aus dem Token und geben das
Ergebnis aus. Fachliche Fehler wirft die domain als DomainError, den
api/interfaces/exception_handler.py in die Antwort uebersetzt. Das Frontend
fragt den Zustand per Polling ueber CurrentGameView ab -- so erfaehrt auch der
zweite Spieler vom Start.

Kommandos an den Spielserver und ein laufender Event-Stream dazu laufen
nicht mehr ueber eigene REST-Endpunkte (ehemals CommandView unter
client/command/ bzw. StreamView unter client/stream/), sondern ueber den
WebSocket (siehe api/interfaces/player/views/consumers.py, EchoConsumer).
"""

# Nur fuer Type Hints: Djangos Standard-User-Model (kein AUTH_USER_MODEL).
# pylint: disable-next=imported-auth-user
from django.contrib.auth.models import User
from django.core.paginator import Page, Paginator
from django.db import transaction
from django.db.models import QuerySet
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from api.domain.games import matchmaking
from api.domain.players import player_in
from api.domain.social import invitations
from api.interfaces.player.roles.has_player_role import HasPlayerRole
from api.interfaces.player.serializers.game_create_serializer import GameCreateSerializer
from api.interfaces.player.serializers.game_detail_serializer import GameDetailSerializer
from api.interfaces.player.serializers.game_join_serializer import GameJoinSerializer
from api.interfaces.player.serializers.game_list_serializer import GameListSerializer
from api.interfaces.player.serializers.game_start_serializer import GameStartSerializer
from api.interfaces.player.views.request_player import request_player, request_user, token_name
from api.models import Game, GameMap, GameStatus, Player


class GameCreateView(APIView):
    """Erstellt ein Spiel mit dem anfragenden Spieler als Host (matchmaking.create_game)."""

    permission_classes = [IsAuthenticated, HasPlayerRole]

    def post(self, request: Request) -> Response:
        serializer: GameCreateSerializer = GameCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        player: Player = request_player(request)
        game: Game = matchmaking.create_game(
            player,
            serializer.validated_data["name"],
            serializer.validated_data["password"],
        )
        return Response(GameDetailSerializer(game, context={"player": player}).data, status=status.HTTP_201_CREATED)


class GameJoinView(APIView):
    """Laesst den anfragenden Spieler einem Spiel beitreten (matchmaking.join_game)."""

    permission_classes = [IsAuthenticated, HasPlayerRole]

    def post(self, request: Request) -> Response:
        serializer: GameJoinSerializer = GameJoinSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        player: Player = request_player(request)
        game: Game = matchmaking.join_game(
            player,
            serializer.validated_data["name"],
            serializer.validated_data["password"],
        )
        return Response(GameDetailSerializer(game, context={"player": player}).data)


class GameStartView(APIView):
    """
    Der Host startet sein Spiel auf der Karte, die er nennt ({"map": "<name>"},
    GameStartSerializer; eine unbekannte gibt 400). Ablauf und Regeln:
    matchmaking.start_game -- synchron, schlaegt die Instanz fehl, gibt es 502.
    """

    permission_classes = [IsAuthenticated, HasPlayerRole]

    def post(self, request: Request) -> Response:
        serializer: GameStartSerializer = GameStartSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        game_map: GameMap = serializer.validated_data["map"]
        user: User = request_user(request)
        game: Game = matchmaking.start_game(user, token_name(request), game_map)
        return Response(GameDetailSerializer(game, context={"player": player_in(game, user)}).data)


class GameListView(APIView):
    """
    Liefert die Spiele in der Lobby mit Name und Anzahl der bereits
    angemeldeten Spieler (1, solange nur der Ersteller da ist, sonst 2).
    Gestartete Spiele fehlen: denen kann ohnehin niemand mehr beitreten.
    Ebenso private, die aus einer Einladung entstanden sind.

    Seitenweise, je PAGE_SIZE Spiele, aelteste zuerst (wer am laengsten
    wartet, steht oben). Die Seite kommt als "?page=" (ab 1); ungueltige
    Werte ergeben Seite 1, zu grosse die letzte -- so landet ein Client,
    dessen Seite durch Spielstarts weggefallen ist, nicht im Leeren. Welche
    Seite tatsaechlich geliefert wurde, steht deshalb mit in der Antwort.

    Mit "?name=" nur das Spiel genau dieses Namens (oder keins) -- dafuer
    schlaegt die Beitreten-Seite das Punktelimit nach, unabhaengig davon,
    auf welcher Seite das Spiel stuende.
    """

    permission_classes = [IsAuthenticated, HasPlayerRole]

    PAGE_SIZE = 20

    def get(self, request: Request) -> Response:
        games: QuerySet[Game] = Game.objects.filter(status=GameStatus.LOBBY, is_private=False).order_by("id")
        name: str | None = request.query_params.get("name")
        if name is not None:
            games = games.filter(name=name)
        page: Page[Game] = Paginator(games, self.PAGE_SIZE).get_page(request.query_params.get("page"))
        serializer: GameListSerializer = GameListSerializer(page.object_list, many=True)
        return Response(
            {
                "games": serializer.data,
                "count": page.paginator.count,
                "page": page.number,
                "page_size": self.PAGE_SIZE,
            }
        )


class CurrentGameView(APIView):
    """
    Liefert das Spiel des anfragenden Spielers samt Status -- fuer die Lobby
    und die "Aktuelles Spiel"-Seite im Frontend, die diesen Endpunkt pollen.

    {"game": null}, wenn der Spieler gerade kein Spiel hat -- der normale,
    haeufigste Fall, deshalb 200 statt 404. Legt kein Player-Objekt an.
    """

    permission_classes = [IsAuthenticated, HasPlayerRole]

    def get(self, request: Request) -> Response:
        user: User = request_user(request)
        game: Game | None = matchmaking.current_game(user)
        if game is None:
            return Response({"game": None})
        return Response({"game": GameDetailSerializer(game, context={"player": player_in(game, user)}).data})


class LeaveGameView(APIView):
    """
    Laesst den anfragenden Spieler sein Spiel verlassen ("Verlassen" auf der
    "Aktuelles Spiel"-Seite im Frontend); die Faelle stehen bei
    matchmaking.leave_game. Seine offenen Einladungen fuehrten danach ins
    Leere und werden mit zurueckgezogen. Legt kein Player-Objekt an.
    """

    permission_classes = [IsAuthenticated, HasPlayerRole]

    def post(self, request: Request) -> Response:
        user: User = request_user(request)
        with transaction.atomic():
            matchmaking.leave_game(user)
            invitations.withdraw(user.player.id)
        return Response({"status": "left"})
