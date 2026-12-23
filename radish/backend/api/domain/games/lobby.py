"""
Was in der Lobby eines Spiels geschieht, bevor es startet: Armee und
Punktelimit waehlen. Dazu die private Lobby, in die man nur ohne Passwort ueber
enter_lobby kommt. Sperren in der Reihenfolge aus matchmaking.py.
"""

# Djangos Standard-User-Model (kein AUTH_USER_MODEL).
# pylint: disable-next=imported-auth-user
from django.contrib.auth.models import User
from django.db import transaction
from django.utils.crypto import get_random_string

from api.domain.armies.usage import lock_army_for_game
from api.domain.errors import Conflict, Forbidden, NotFound
from api.domain.games.matchmaking import check_seat_free, create_game, lock_game_of, lock_player_outside_games
from api.domain.players import player_in
from api.models import Army, Game, GameStatus, Player


def choose_army(user: User, army_id: int) -> Game:
    """Waehlt die eigene Armee fuer das Spiel, in dessen Lobby der User ist; ersetzt eine fruehere Wahl.

    Args:
        user: Host oder zweiter Spieler.
        army_id: Eine Armee dieses Spielers.

    Returns:
        Das Spiel mit der neuen Armee.

    Raises:
        Conflict: Der User ist in keinem Spiel, oder es ist schon gestartet.
        Invalid: Die Armee gehoert ihm nicht, ist leer oder kostet mehr als das
            aktuelle Punktelimit.
    """
    with transaction.atomic():
        game: Game = lock_game_of(user)
        _check_in_lobby(game)
        player: Player = player_in(game, user)
        army: Army = lock_army_for_game(player, army_id, game.points_limit)
        if game.host_id == player.id:
            game.host_army = army
        else:
            game.second_player_army = army
        game.save(update_fields=["host_army", "second_player_army"])
    return game


def choose_points_limit(user: User, points_limit: int) -> Game:
    """Setzt das Punktelimit des Spiels, in dessen Lobby der Host ist.

    Schon gewaehlte Armeen bleiben stehen, auch wenn sie nun zu teuer sind;
    dann scheitert erst der Start (matchmaking.start_game).

    Args:
        user: Der Host.
        points_limit: Ein Wert aus POINTS_LIMIT_CHOICES (prueft der Serializer).

    Returns:
        Das Spiel mit dem neuen Limit.

    Raises:
        Conflict: Der User ist in keinem Spiel, oder es ist schon gestartet.
        Forbidden: Der User ist nicht der Host.
    """
    with transaction.atomic():
        game: Game = lock_game_of(user)
        if game.host_id != player_in(game, user).id:
            raise Forbidden("Nur der Host kann das Punktelimit wählen.")
        _check_in_lobby(game)
        game.points_limit = points_limit
        game.save(update_fields=["points_limit"])
    return game


def open_private_lobby(host: Player) -> Game:
    """Eroeffnet ein Spiel, das in keiner Liste steht und dessen Passwort niemand kennt.

    Args:
        host: Der Host; darf in keinem Spiel sein.

    Returns:
        Das neue Spiel in der Lobby.

    Raises:
        Conflict: Der Host ist schon in einem Spiel, oder kein Server ist frei.
    """
    return create_game(host, f"Einladung-{get_random_string(8)}", get_random_string(32), is_private=True)


def enter_lobby(player: Player, game_id: int) -> Game:
    """Setzt einen Spieler ohne Passwort in die Lobby genau dieses Spiels.

    Ob er dort eintreten darf, hat der Aufrufer geprueft.

    Args:
        player: Der Eintretende; darf in keinem Spiel sein.
        game_id: Id des Spiels.

    Returns:
        Das Spiel mit "player" als zweitem Spieler.

    Raises:
        Conflict: "player" ist schon in einem Spiel, oder der Platz ist belegt.
        NotFound: Das Spiel gibt es nicht mehr, oder es ist nicht mehr in der Lobby.
    """
    with transaction.atomic():
        lock_player_outside_games(player)
        game: Game | None = Game.objects.select_for_update().filter(pk=game_id, status=GameStatus.LOBBY).first()
        if game is None:
            raise NotFound("Diese Lobby gibt es nicht mehr.")
        check_seat_free(game)
        game.second_player = player
        game.save(update_fields=["second_player"])
    return game


def _check_in_lobby(game: Game) -> None:
    if game.status != GameStatus.LOBBY:
        raise Conflict("Das Spiel wurde bereits gestartet.")
