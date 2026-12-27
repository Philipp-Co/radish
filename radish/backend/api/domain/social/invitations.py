"""
Einladungen zu einem Spiel. Die Lobby entsteht schon beim Einladen; der
Eingeladene betritt sie erst, wenn er annimmt.

Sperren: erst alles, was das LobbyGateway sperrt, zuletzt die Zeilen von social.
Wer ein Spiel verlaesst, sperrt in derselben Reihenfolge (LeaveGameView).
"""

import logging

from django.db import transaction
from django.db.models import QuerySet

from api.domain.errors import NotFound
from api.domain.social.lobby_gateway import LobbyGateway
from api.domain.social.reachability import check_reachable
from api.domain.social.users import lock_pair
from api.models.social import GameInvitation

logger = logging.getLogger(__name__)

NO_INVITATION: str = "Diese Einladung gibt es nicht mehr."


def invite(lobbies: LobbyGateway, sender_id: int, recipient_id: int) -> None:
    """Eroeffnet eine Lobby fuer den Einladenden und laedt den anderen dorthin ein.

    Aeltere Einladungen des Einladenden verfallen: ihre Lobby gibt es nicht mehr,
    sonst haette er keine neue eroeffnen koennen.

    Args:
        lobbies: Zugang zu den Lobbys.
        sender_id: Id des Einladenden.
        recipient_id: Id des Eingeladenen.

    Raises:
        Invalid: Man laedt sich selbst ein.
        Conflict: Der Einladende ignoriert den anderen oder ist schon in einem
            Spiel, oder es ist kein Platz fuer ein weiteres.
        Forbidden: Der andere ignoriert den Einladenden.
    """
    # Vor der Lobby, damit ein Ignorierter nicht erst einen Platz belegt.
    check_reachable(sender_id, recipient_id)
    with transaction.atomic():
        lobby_id: int = lobbies.open(sender_id)
        lock_pair(sender_id, recipient_id)
        # Noch einmal unter der Sperre: der andere kann inzwischen ignorieren.
        check_reachable(sender_id, recipient_id)
        withdraw(sender_id)
        GameInvitation.objects.create(sender_id=sender_id, recipient_id=recipient_id, lobby_id=lobby_id)
    logger.info("Einladung von %s an %s angelegt.", sender_id, recipient_id)


def accept(lobbies: LobbyGateway, sender_id: int, recipient_id: int) -> None:
    """Nimmt eine Einladung an: der Eingeladene betritt die Lobby.

    Darf nicht in einer Transaktion des Aufrufers laufen: gibt es die Lobby
    nicht mehr, wird die Einladung geloescht, obwohl die Funktion scheitert.

    Args:
        lobbies: Zugang zu den Lobbys.
        sender_id: Id des Einladenden.
        recipient_id: Id des Eingeladenen, der annimmt.

    Raises:
        NotFound: Es gibt die Einladung oder die Lobby nicht (mehr).
        Conflict: Der Eingeladene ist schon in einem Spiel; die Einladung bleibt.
    """
    invitation: GameInvitation | None = GameInvitation.objects.filter(
        sender_id=sender_id, recipient_id=recipient_id
    ).first()
    if invitation is None:
        raise NotFound(NO_INVITATION)
    # Ueber den Schluessel: eine inzwischen neue Einladung desselben Paares bleibt unberuehrt.
    accepted: QuerySet[GameInvitation] = GameInvitation.objects.filter(pk=invitation.pk)
    try:
        with transaction.atomic():
            lobbies.join(invitation.lobby_id, recipient_id)
            # Inzwischen zurueckgezogen: der Beitritt wird zurueckgerollt.
            _remove(accepted)
    except NotFound:
        accepted.delete()
        raise
    logger.info("Einladung von %s an %s angenommen.", sender_id, recipient_id)


def decline(sender_id: int, recipient_id: int) -> None:
    """Lehnt eine Einladung ab; Lobby und Einladender bleiben, wie sie sind.

    Args:
        sender_id: Id des Einladenden.
        recipient_id: Id des Eingeladenen, der ablehnt.

    Raises:
        NotFound: Es gibt die Einladung nicht (mehr).
    """
    _remove(GameInvitation.objects.filter(sender_id=sender_id, recipient_id=recipient_id))
    logger.info("Einladung von %s an %s abgelehnt.", sender_id, recipient_id)


def withdraw(sender_id: int) -> None:
    """Zieht alle offenen Einladungen eines Users zurueck, etwa weil er seine Lobby verlaesst.

    Args:
        sender_id: Id des Einladenden.
    """
    GameInvitation.objects.filter(sender_id=sender_id).delete()


def withdraw_for_lobby(lobby_id: int) -> None:
    """Zieht die Einladungen in eine Lobby zurueck, die es nicht mehr gibt.

    Args:
        lobby_id: Id der Lobby.
    """
    GameInvitation.objects.filter(lobby_id=lobby_id).delete()


def inviting_users(recipient_id: int) -> list[int]:
    """Laedt, wer einen User eingeladen hat.

    Args:
        recipient_id: Id des Eingeladenen.

    Returns:
        Die Ids der Einladenden, die neueste Einladung zuerst.
    """
    return list(
        GameInvitation.objects.filter(recipient_id=recipient_id).order_by("-id").values_list("sender_id", flat=True)
    )


def _remove(invitations: QuerySet[GameInvitation]) -> None:
    removed: int
    removed, _ = invitations.delete()
    if not removed:
        raise NotFound(NO_INVITATION)
