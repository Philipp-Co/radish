"""
Das Ende eines Spiels: beim Verlassen (matchmaking.leave_game, Spieler) und
wenn die Instanz das Spielende meldet (GameFinishedView, interfaces/servers).
"""

from django.db import transaction

from api.domain.servers import instance_client
from api.models import Game, GameServer


def discard_game(game: Game) -> GameServer:
    """
    Loescht das Spiel (Spieler und Armeen sind damit wieder frei) und gibt
    seinen Server frei, damit ihn das naechste Erstellen vergeben kann.
    Liefert den Server. Die Instanz erfaehrt davon nichts -- fuer ein Spiel in
    der Lobby, von dem sie noch nichts weiss.

    Erwartet eine Transaktion, die "game" gesperrt haelt (select_for_update).
    """
    server: GameServer = game.server
    game.delete()
    server.is_occupied = False
    server.save(update_fields=["is_occupied"])
    return server


def end_started_game(game: Game) -> None:
    """
    Beendet ein gestartetes Spiel fuer beide Spieler wie discard_game; nach
    dem Commit entzieht die Instanz die Zugangscodes und verwirft das Spiel
    (instance_client.cancel_game).

    Erwartet eine Transaktion, die "game" gesperrt haelt (select_for_update).
    """
    server: GameServer = discard_game(game)
    transaction.on_commit(lambda: instance_client.cancel_game(server))
