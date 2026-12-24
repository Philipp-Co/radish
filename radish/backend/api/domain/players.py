"""
Der Player zu einem angemeldeten Django-User. Den Namen liefert die
Schnittstelle aus dem Access-Token ("preferred_username", siehe
interfaces/player/views/request_player.py); hier wird er nur gespeichert.
"""

from collections.abc import Iterable

# Djangos Standard-User-Model (kein AUTH_USER_MODEL).
# pylint: disable-next=imported-auth-user
from django.contrib.auth.models import User

from api.domain.errors import NotFound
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


def player_by_name(name: str) -> Player:
    """Sucht den Player mit genau diesem Namen.

    Args:
        name: Der ganze Name; Gross- und Kleinschreibung ist egal.

    Returns:
        Der Player. Tragen mehrere den Namen, der neueste: Keycloak vergibt den
        Namen eines geloeschten Kontos neu, der alte Player bleibt aber stehen.

    Raises:
        NotFound: Es gibt keinen Player mit diesem Namen.
    """
    player: Player | None = Player.objects.filter(name__iexact=name).order_by("-id").first()
    if player is None:
        raise NotFound("Es gibt keinen Spieler mit diesem Namen.")
    return player


def player_by_identifier(identifier: str) -> Player:
    """Sucht den Player mit dieser oeffentlichen Kennung.

    Args:
        identifier: Die Kennung (Player.identifier).

    Returns:
        Der Player.

    Raises:
        NotFound: Es gibt keinen Player mit dieser Kennung.
    """
    player: Player | None = Player.objects.filter(identifier=identifier).first()
    if player is None:
        raise NotFound("Diesen Spieler gibt es nicht.")
    return player


def players_by_id(player_ids: Iterable[int]) -> dict[int, Player]:
    """Laedt mehrere Player in einer Abfrage.

    Args:
        player_ids: Interne Ids (Player.id).

    Returns:
        Die Player zu ihrer Id; unbekannte Ids fehlen.
    """
    return Player.objects.in_bulk(player_ids)
