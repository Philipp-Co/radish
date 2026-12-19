"""
Der Player zu einem angemeldeten Django-User. Den Namen liefert die
Schnittstelle aus dem Access-Token ("preferred_username", siehe
interfaces/player/views/request_player.py); hier wird er nur gespeichert.
"""

# Djangos Standard-User-Model (kein AUTH_USER_MODEL).
# pylint: disable-next=imported-auth-user
from django.contrib.auth.models import User

from api.models import Game, Player


def player_for_user(user: User, name: str) -> Player:
    """
    Der Player des Users; gibt es noch keinen, wird er jetzt angelegt (die
    oeffentliche Kennung erzeugt Player.save()). Der Name wird nachgezogen.
    """
    player: Player
    player, _ = Player.objects.get_or_create(user=user)
    sync_player_name(player, name)
    return player


def sync_player_name(player: Player, name: str) -> None:
    """Uebernimmt den Namen aus Keycloak, falls er sich geaendert hat ("" aendert nichts)."""
    if name and name != player.name:
        player.name = name
        player.save(update_fields=["name"])


def player_in(game: Game, user: User) -> Player:
    """
    Der Player des Users in einem Spiel, in dem er steckt (Host oder zweiter
    Spieler). Das Spiel sollte host und second_player schon geladen haben.
    """
    if game.host.user_id == user.id:
        return game.host
    # Steckt der User im Spiel und ist nicht Host, ist er der zweite Spieler.
    assert game.second_player is not None
    return game.second_player
