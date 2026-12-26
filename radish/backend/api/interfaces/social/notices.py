"""
Hinweise des Freundesystems an den anderen Spieler. Verschickt werden sie hier und
nicht in domain/social/, weil social kein anderes Subsystem kennt (ADR 3).
"""

from datetime import timedelta
from enum import StrEnum

from api.domain.notifications.notifications import notify
from api.models import Player


class NoticeSender(StrEnum):
    """Die Absender von social: die Komponente, die den Hinweis verschickt, nie der Spieler (ADR 7)."""

    CHAT = "social.chat"
    FRIENDS = "social.friends"
    INVITATIONS = "social.invitations"


CHAT_MESSAGE_VALID: timedelta = timedelta(minutes=1)
INVITATION_VALID: timedelta = timedelta(minutes=15)
FRIEND_REQUEST_VALID: timedelta = timedelta(days=1)
FRIEND_CONFIRMED_VALID: timedelta = timedelta(days=1)

# Ungekuerzt (255 Zeichen) koennte der Name MAX_MESSAGE_BYTES ueberschreiten, und
# notify wiese den Hinweis ab.
MAX_NAME_LENGTH: int = 64


def notify_chat_message(player: Player, receiver_id: int) -> None:
    """Weist auf eine neue Chatnachricht hin; ihr Text steht nicht im Hinweis.

    Args:
        player: Wer die Nachricht geschrieben hat.
        receiver_id: Id ihres Empfaengers (Player.id).
    """
    _notify(NoticeSender.CHAT, player, receiver_id, CHAT_MESSAGE_VALID, "hat dir eine Nachricht geschrieben.")


def notify_invitation(player: Player, receiver_id: int) -> None:
    """Weist auf eine Einladung zu einem Spiel hin.

    Args:
        player: Der Einladende.
        receiver_id: Id des Eingeladenen (Player.id).
    """
    _notify(NoticeSender.INVITATIONS, player, receiver_id, INVITATION_VALID, "hat dich zum Spielen aufgefordert.")


def notify_friend_request(player: Player, receiver_id: int) -> None:
    """Weist auf eine neue Freundschaftsanfrage hin.

    Args:
        player: Der Anfragende.
        receiver_id: Id des Angefragten (Player.id).
    """
    _notify(NoticeSender.FRIENDS, player, receiver_id, FRIEND_REQUEST_VALID, "möchte mit dir befreundet sein.")


def notify_friend_confirmed(player: Player, receiver_id: int) -> None:
    """Sagt dem Anfragenden, dass seine Freundschaftsanfrage angenommen ist.

    Args:
        player: Wer die Anfrage angenommen hat.
        receiver_id: Id dessen, der angefragt hatte (Player.id).
    """
    _notify(
        NoticeSender.FRIENDS, player, receiver_id, FRIEND_CONFIRMED_VALID, "hat deine Freundschaftsanfrage angenommen."
    )


def _notify(sender: NoticeSender, player: Player, receiver_id: int, valid_duration: timedelta, event: str) -> None:
    notify(sender, receiver_id, valid_duration, f"{player.name[:MAX_NAME_LENGTH]} {event}")
