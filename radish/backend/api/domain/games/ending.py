"""
Das Ende eines Spiels: beim Verlassen (matchmaking.leave_game, Spieler), wenn
die Instanz das Spielende meldet (GameFinishedView, interfaces/servers) und wenn
sich ihr Server abmeldet (remove_server).

Zu einem Spiel in der Lobby kann es eine Einladung geben. Dieses Thema kennt sie
nicht (ADR 3): wer hier ein solches Spiel beendet, zieht sie in der
Interface-Schicht zurueck (social.invitations).
"""

from django.db import transaction

from api.domain.errors import NotFound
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


def remove_server(name: str) -> int | None:
    """Entfernt einen Server; das Spiel, das ihn belegt, verschwindet mit ihm.

    Args:
        name: Name des Servers.

    Returns:
        Die Id des verschwundenen Spiels, None, wenn der Server frei war.

    Raises:
        NotFound: Es gibt keinen Server mit diesem Namen.
    """
    with transaction.atomic():
        # Erst das Spiel sperren: wer gerade beitritt, ist danach fertig oder findet es nicht mehr.
        game: Game | None = Game.objects.select_for_update(of=("self",)).filter(server__name=name).first()
        deleted: int
        deleted, _ = GameServer.objects.filter(name=name).delete()
        if not deleted:
            raise NotFound("Diesen Server gibt es nicht.")
    return game.pk if game is not None else None
