"""
Matchmaking: ein Spiel erstellen, ihm beitreten, es als Host starten und es
wieder verlassen, dazu das Spiel eines Spielers abfragen.

Ein Spiel beginnt in der Lobby (models.GameStatus): erst wenn der Host startet
und die Instanz das Spiel im selben Aufruf aufgesetzt hat, laeuft es.

Fehler sind DomainErrors (api/domain/errors.py); sie rollen die Transaktion
zurueck. Den Spieler bestimmt die Schnittstelle aus dem Access-Token
(domain/players.py) -- ein Client kann keinen anderen nennen.

Sperren, immer in dieser Reihenfolge: erst der Spieler (Erstellen, Beitreten),
dann das Spiel, dann die Armee (armies/usage.py), dann der Server. Wer nur einen
Teil braucht, laesst die anderen aus, kehrt die Reihenfolge aber nie um.
"""

import logging

# Djangos Standard-User-Model (kein AUTH_USER_MODEL).
# pylint: disable-next=imported-auth-user
from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.db.models import Q

from api.domain.armies.queries import armies_with_costs
from api.domain.armies.usage import army_problem
from api.domain.errors import Conflict, Forbidden, Invalid, NotFound, ServiceFailed
from api.domain.games.ending import discard_game, end_started_game
from api.domain.players import player_in, sync_player_name
from api.domain.servers import access, instance_client
from api.models import POINTS_LIMIT_CHOICES, Army, Game, GameMap, GameServer, GameStatus, Player

logger = logging.getLogger(__name__)

# Game.name ist unique: GameJoinView findet ein Spiel ueber genau diesen Namen.
NAME_TAKEN: str = "Es gibt schon ein Spiel mit diesem Namen."


def create_game(player: Player, name: str, password: str, is_private: bool = False) -> Game:
    """Erstellt ein Spiel in der Lobby, noch ohne Armee und mit dem kleinsten Punktelimit.

    Beides waehlt man danach in der Lobby (lobby.py). Das Spiel bekommt fest
    einen freien Server zugewiesen.

    Wollen zwei Anfragen denselben Namen gleichzeitig, kommen beide durch die
    erste Pruefung, und die zweite scheitert erst am Constraint: sie bekommt
    dieselbe Meldung, und die Transaktion gibt ihren Server wieder frei.

    Args:
        player: Der Host; darf in keinem Spiel sein.
        name: Name des Spiels, ueber den man ihm beitritt.
        password: Lobby-Passwort.
        is_private: Laesst das Spiel in der Liste der offenen Spiele weg.

    Returns:
        Das neue Spiel.

    Raises:
        Invalid: Der Name ist vergeben (Feld "name").
        Conflict: Der Spieler ist schon in einem Spiel, oder kein Server ist frei.
    """
    _check_name_free(name)
    try:
        return _create_locked(player, name, password, is_private)
    except IntegrityError:
        # Nur der Namenskonflikt ist erwartet; alles andere bleibt ein Fehler.
        if not Game.objects.filter(name=name).exists():
            raise
        raise Invalid(NAME_TAKEN, field="name") from None


def join_game(player: Player, name: str, password: str) -> Game:
    """Setzt "player" als zweiten Spieler in das Spiel dieses Namens, noch ohne Armee.

    Das Spiel bleibt gesperrt, damit nicht zwei Spieler zugleich den freien
    Platz belegen.

    Args:
        player: Der Beitretende; darf in keinem Spiel sein.
        name: Name des Spiels.
        password: Lobby-Passwort.

    Returns:
        Das Spiel mit dem neuen zweiten Spieler.

    Raises:
        NotFound: Es gibt kein Spiel mit diesem Namen.
        Forbidden: Das Passwort stimmt nicht.
        Conflict: Der Spieler ist schon in einem Spiel, oder das Spiel ist voll
            oder nicht mehr in der Lobby.
    """
    with transaction.atomic():
        lock_player_outside_games(player)
        game: Game | None = Game.objects.select_for_update().filter(name=name).first()
        if game is None:
            raise NotFound("Spiel nicht gefunden.")
        _check_joinable(game, password)
        game.second_player = player
        game.save(update_fields=["second_player"])
    return game


def start_game(user: User, player_name: str, game_map: GameMap) -> Game:
    """
    Der Host startet sein Spiel auf "game_map". Voraussetzungen:
    - Der User ist in einem Spiel (sonst Conflict) und dort Host (sonst Forbidden).
    - Das Spiel ist in der Lobby und hat einen zweiten Spieler (sonst Conflict).
    - Beide haben eine Armee gewaehlt, und beide passen noch zum Punktelimit
      (sonst Conflict): seit der Wahl koennen sich das Limit und die Preise im
      Katalog geaendert haben.

    Synchron: die Instanz setzt das Spiel noch in diesem Aufruf auf. Klappt
    das, laeuft es (RUNNING); sonst ServiceFailed, und es bleibt in der Lobby.

    Die Zeile des Spiels bleibt gesperrt, auch waehrend des Aufrufs an die
    Instanz: ein gleichzeitiges Verlassen oder ein zweiter Start wartet. Das
    Aufsetzen ist kurz (instance_client.TIMEOUT_SECONDS), die Sperre also auch.
    """
    with transaction.atomic():
        game: Game = lock_game_of(user)
        # Der Name wird vor dem Start nachgezogen: das Startdokument liest ihn
        # aus game.host bzw. game.second_player -- demselben Objekt.
        player: Player = player_in(game, user)
        sync_player_name(player, player_name)
        _check_startable(game, player)

        # Neue Codes fuer jeden Start: die Instanz nimmt sie in ihre Whitelist,
        # der Consumer setzt sie vor die Nachrichten (access.py). Gespeichert
        # wird erst, wenn die Instanz das Spiel aufgesetzt hat.
        game.host_zucchini_code = access.new_zucchini_code()
        game.second_player_zucchini_code = access.new_zucchini_code()
        try:
            instance_client.start_game(game, game_map)
        except instance_client.InstanceError as exc:
            raise ServiceFailed(f"Spielinstanz konnte nicht gestartet werden: {exc}") from exc

        game.status = GameStatus.RUNNING
        game.save(update_fields=["status", "host_zucchini_code", "second_player_zucchini_code"])
        logger.info("Spiel %r auf Karte %r gestartet.", game.name, game_map.name)
    return game


def current_game(user: User) -> Game | None:
    """
    Das Spiel des Users (Host oder zweiter Spieler) oder None. Eine Abfrage,
    samt allem, was die Ausgabe liest (Spieler und Armeenamen); ohne
    Player-Objekt findet sie keins.
    """
    return (
        Game.objects.select_related("host", "second_player", "host_army", "second_player_army")
        .filter(Q(host__user=user) | Q(second_player__user=user))
        .first()
    )


def leave_game(user: User) -> None:
    """
    Nimmt den User aus seinem Spiel heraus. Ist es gestartet, endet es fuer
    beide (ending.end_started_game). In der Lobby:
    - Der zweite Spieler verlaesst: sein Platz wird frei, das Spiel bleibt.
    - Der Host verlaesst: gibt es einen zweiten Spieler, rueckt der mit seiner
      Armee zum Host auf; sonst wird das Spiel geloescht und sein Server frei
      (ending.discard_game). Die Instanz weiss davon noch nichts.

    NotFound ohne Player-Objekt (es wird keins angelegt), Conflict ohne Spiel.
    Das Spiel bleibt gesperrt, damit Host und zweiter Spieler nicht zugleich
    verlassen und sich gegenseitig aushebeln.
    """
    player: Player | None = Player.objects.filter(user=user).first()
    if player is None:
        raise NotFound("Kein Spieler-Profil vorhanden -- noch nie ein Spiel erstellt oder ihm beigetreten.")
    with transaction.atomic():
        game: Game | None = (
            Game.objects.select_for_update()
            .select_related("server")
            .filter(Q(host=player) | Q(second_player=player))
            .first()
        )
        if game is None:
            raise Conflict("Spieler ist in keinem Spiel.")
        _leave(game, player)


def _check_name_free(name: str) -> None:
    if Game.objects.filter(name=name).exists():
        raise Invalid(NAME_TAKEN, field="name")


def _create_locked(player: Player, name: str, password: str, is_private: bool) -> Game:
    """Der Teil von create_game, der in einer Transaktion laeuft (Sperren siehe Modulkopf)."""
    with transaction.atomic():
        lock_player_outside_games(player)
        server: GameServer = _occupy_free_server()
        return Game.objects.create(
            name=name,
            password=password,
            server=server,
            host=player,
            points_limit=POINTS_LIMIT_CHOICES[0],
            is_private=is_private,
        )


def lock_player_outside_games(player: Player) -> None:
    """Sperrt die Zeile des Spielers und prueft erst dann, dass er in keinem Spiel ist.

    Nur create_game, join_game und lobby.enter_lobby setzen einen Spieler in
    ein Spiel, und alle holen sich zuerst diese Sperre: zwei gleichzeitige Anfragen desselben
    Spielers (etwa ein Doppelklick) laufen so nacheinander, die zweite sieht
    das Spiel der ersten. Ein Constraint kann die Regel nicht ausdruecken, sie
    geht ueber zwei Spalten (host, second_player).

    no_key=True (FOR NO KEY UPDATE): zwei solche Sperren schliessen sich aus,
    die Schluesselsperre, die Postgres beim Einfuegen eines Fremdschluessels
    auf den Spieler nimmt (Game.host, Army.player), aber nicht. Ein einfaches
    FOR UPDATE liesse solche Einfuegungen warten und kann mit einer
    Server-Sperre zur Verklemmung werden. Niemand sonst sperrt Player-Zeilen.

    Args:
        player: Der Spieler; gesperrt bis zum Ende der laufenden Transaktion.

    Raises:
        Conflict: Er ist schon Host oder zweiter Spieler eines Spiels.
    """
    Player.objects.select_for_update(no_key=True).get(pk=player.pk)
    if Game.objects.filter(Q(host=player) | Q(second_player=player)).exists():
        raise Conflict("Spieler ist bereits in einem Spiel.")


def _occupy_free_server() -> GameServer:
    """
    Sperrt einen freien Server und markiert ihn als belegt (sonst Conflict) --
    gesperrt, damit zwei Anfragen sich nicht denselben schnappen.
    """
    server: GameServer | None = GameServer.objects.select_for_update().filter(is_occupied=False).first()
    if server is None:
        raise Conflict("Keine freie Serverinstanz verfuegbar.")
    server.is_occupied = True
    server.save(update_fields=["is_occupied"])
    return server


def _check_joinable(game: Game, password: str) -> None:
    """Ob man dem (gesperrten) Spiel mit diesem Passwort beitreten kann."""
    if game.password != password:
        raise Forbidden("Falsches Passwort.")
    check_seat_free(game)


def check_seat_free(game: Game) -> None:
    """Prueft, dass ein Spiel noch einen zweiten Spieler aufnimmt.

    Args:
        game: Das Spiel, gesperrt, damit der Platz frei bleibt.

    Raises:
        Conflict: Der Platz ist belegt, oder das Spiel ist nicht mehr in der Lobby.
    """
    if game.second_player_id or game.status != GameStatus.LOBBY:
        raise Conflict("Spiel ist bereits voll.")


def lock_game_of(user: User) -> Game:
    """Laedt das Spiel des Users und sperrt es bis zum Ende der laufenden Transaktion.

    Args:
        user: Host oder zweiter Spieler.

    Returns:
        Das Spiel samt allem, was Start und Ausgabe lesen.

    Raises:
        Conflict: Der User ist in keinem Spiel.
    """
    # of=("self",): nur die Zeile des Spiels -- second_player ist nullable, und
    # durch einen Outer Join sperrt Postgres nicht.
    game: Game | None = (
        Game.objects.select_for_update(of=("self",))
        .select_related("server", "host", "second_player", "host_army", "second_player_army")
        .filter(Q(host__user=user) | Q(second_player__user=user))
        .first()
    )
    if game is None:
        raise Conflict("Spieler ist in keinem Spiel.")
    return game


def _check_startable(game: Game, player: Player) -> None:
    """
    Ob "player" das (gesperrte) Spiel starten darf: er ist Host, das Spiel ist
    in der Lobby, hat einen zweiten Spieler, und beide Armeen passen noch.
    """
    if game.host_id != player.id:
        raise Forbidden("Nur der Host kann das Spiel starten.")
    if game.status != GameStatus.LOBBY:
        raise Conflict("Das Spiel wurde bereits gestartet.")
    if not game.second_player_id:
        raise Conflict("Es fehlt noch ein zweiter Spieler.")
    _check_armies_fit(game)


def _check_armies_fit(game: Game) -> None:
    """Beide Armeen noch einmal gegen das Punktelimit (sonst Conflict)."""
    army_ids: tuple[int | None, int | None] = (game.host_army_id, game.second_player_army_id)
    if None in army_ids:
        raise Conflict("Es fehlt noch eine Armee.")
    # Der Schluessel int | None passt zum Typ von army_ids.
    armies: dict[int | None, Army] = dict(armies_with_costs().in_bulk(army_ids))
    army_id: int | None
    for army_id in army_ids:
        problem: str | None = army_problem(armies.get(army_id), game.points_limit)
        if problem is not None:
            raise Conflict(problem)


def _leave(game: Game, player: Player) -> None:
    """Die Faelle von leave_game, in der Transaktion, die "game" gesperrt haelt."""
    if game.status != GameStatus.LOBBY:
        end_started_game(game)
    elif game.second_player_id == player.id:
        game.second_player = None
        game.second_player_army = None
        game.save(update_fields=["second_player", "second_player_army"])
    elif game.second_player is not None:
        game.host = game.second_player
        game.host_army = game.second_player_army
        game.second_player = None
        game.second_player_army = None
        game.save(update_fields=["host", "host_army", "second_player", "second_player_army"])
    else:
        discard_game(game)
