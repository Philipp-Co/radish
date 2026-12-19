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
from api.domain.armies.usage import army_problem, lock_army_for_game
from api.domain.errors import Conflict, Forbidden, Invalid, NotFound, ServiceFailed
from api.domain.games.ending import discard_game, end_started_game
from api.domain.players import player_in, sync_player_name
from api.domain.servers import access, instance_client
from api.models import Army, Game, GameMap, GameServer, GameStatus, Player

logger = logging.getLogger(__name__)

# Game.name ist unique: GameJoinView findet ein Spiel ueber genau diesen Namen.
NAME_TAKEN: str = "Es gibt schon ein Spiel mit diesem Namen."


def create_game(player: Player, name: str, password: str, points_limit: int, army_id: int) -> Game:
    """
    Erstellt ein Spiel mit "player" als Host. Voraussetzungen:
    - Der Name ist noch nicht vergeben (sonst Invalid am Feld "name").
    - Der Spieler ist in keinem Spiel (sonst Conflict).
    - Die Armee passt zum Punktelimit (sonst Invalid, armies/usage.py).
    - Es gibt einen freien Server; er wird dem Spiel fest zugewiesen (sonst Conflict).

    Wollen zwei Anfragen denselben Namen gleichzeitig, kommen beide durch die
    erste Pruefung, und die zweite scheitert erst am Constraint: sie bekommt
    dieselbe Meldung, und die Transaktion gibt ihren Server wieder frei.
    """
    _check_name_free(name)
    try:
        return _create_locked(player, name, password, points_limit, army_id)
    except IntegrityError:
        # Nur der Namenskonflikt ist erwartet; alles andere bleibt ein Fehler.
        if not Game.objects.filter(name=name).exists():
            raise
        raise Invalid(NAME_TAKEN, field="name") from None


def join_game(player: Player, name: str, password: str, army_id: int) -> Game:
    """
    Setzt "player" als zweiten Spieler in das Spiel dieses Namens.
    Voraussetzungen:
    - Der Spieler ist in keinem Spiel (sonst Conflict).
    - Das Spiel gibt es (sonst NotFound), das Passwort stimmt (sonst Forbidden).
    - Es hat noch keinen zweiten Spieler und ist in der Lobby (sonst Conflict).
    - Die Armee passt zum Punktelimit des Spiels (sonst Invalid).

    Das Spiel bleibt gesperrt, damit nicht zwei Spieler zugleich den freien
    Platz belegen.
    """
    with transaction.atomic():
        _lock_player_outside_games(player)
        game: Game | None = Game.objects.select_for_update().filter(name=name).first()
        if game is None:
            raise NotFound("Spiel nicht gefunden.")
        _check_joinable(game, password)
        army: Army = lock_army_for_game(player, army_id, game.points_limit)
        game.second_player = player
        game.second_player_army = army
        game.save(update_fields=["second_player", "second_player_army"])
    return game


def start_game(user: User, player_name: str, game_map: GameMap) -> Game:
    """
    Der Host startet sein Spiel auf "game_map". Voraussetzungen:
    - Der User ist in einem Spiel (sonst Conflict) und dort Host (sonst Forbidden).
    - Das Spiel ist in der Lobby und hat einen zweiten Spieler (sonst Conflict).
    - Beide Armeen passen noch zum Punktelimit (sonst Conflict): seit dem
      Erstellen bzw. Beitreten koennen sich die Preise im Katalog geaendert haben.

    Synchron: die Instanz setzt das Spiel noch in diesem Aufruf auf. Klappt
    das, laeuft es (RUNNING); sonst ServiceFailed, und es bleibt in der Lobby.

    Die Zeile des Spiels bleibt gesperrt, auch waehrend des Aufrufs an die
    Instanz: ein gleichzeitiges Verlassen oder ein zweiter Start wartet. Das
    Aufsetzen ist kurz (instance_client.TIMEOUT_SECONDS), die Sperre also auch.
    """
    with transaction.atomic():
        game: Game = _lock_game_of(user)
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


def _create_locked(player: Player, name: str, password: str, points_limit: int, army_id: int) -> Game:
    """Der Teil von create_game, der in einer Transaktion laeuft (Sperren siehe Modulkopf)."""
    with transaction.atomic():
        _lock_player_outside_games(player)
        army: Army = lock_army_for_game(player, army_id, points_limit)
        server: GameServer = _occupy_free_server()
        return Game.objects.create(
            name=name,
            password=password,
            server=server,
            host=player,
            points_limit=points_limit,
            host_army=army,
        )


def _lock_player_outside_games(player: Player) -> None:
    """
    Sperrt die Zeile des Spielers bis zum Ende der laufenden Transaktion und
    prueft erst dann, dass er in keinem Spiel Host oder Mitspieler ist (sonst
    Conflict).

    Nur create_game und join_game setzen einen Spieler in ein Spiel, und beide
    holen sich zuerst diese Sperre: zwei gleichzeitige Anfragen desselben
    Spielers (etwa ein Doppelklick) laufen so nacheinander, die zweite sieht
    das Spiel der ersten. Ein Constraint kann die Regel nicht ausdruecken, sie
    geht ueber zwei Spalten (host, second_player).

    no_key=True (FOR NO KEY UPDATE): zwei solche Sperren schliessen sich aus,
    die Schluesselsperre, die Postgres beim Einfuegen eines Fremdschluessels
    auf den Spieler nimmt (Game.host, Army.player), aber nicht. Ein einfaches
    FOR UPDATE liesse solche Einfuegungen warten und kann mit einer
    Server-Sperre zur Verklemmung werden. Niemand sonst sperrt Player-Zeilen.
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
    if game.second_player_id or game.status != GameStatus.LOBBY:
        raise Conflict("Spiel ist bereits voll.")


def _lock_game_of(user: User) -> Game:
    """
    Das Spiel des Users, gesperrt, samt allem, was Start und Ausgabe lesen
    (sonst Conflict). of=("self",): nur die Zeile des Spiels -- second_player
    ist nullable, und durch einen Outer Join sperrt Postgres nicht.
    """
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
    # in_bulk laesst None weg. Der Schluessel int | None, damit get() auch eine
    # fehlende Armee nachschlaegt -- sie fehlt dann und ist ein Problem.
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
