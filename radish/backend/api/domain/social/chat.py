"""
Chatnachrichten. Die Tabelle ist ein Postfach, kein Archiv: eine Nachricht liegt
darin nur, bis ihr Empfaenger sie bekommen und das bestaetigt hat. Den Verlauf
haelt der Browser.

Nur diese Datei kennt die Tabelle, damit die Ablage austauschbar bleibt. Der Text
einer Nachricht kommt nie ins Log.
"""

import logging

from django.db import transaction
from django.db.models import Max, QuerySet

from api.domain.errors import Conflict
from api.domain.social.reachability import check_reachable
from api.domain.social.users import check_not_self, lock_pair
from api.models.social import ChatMessage

logger = logging.getLogger(__name__)

# So viele Nachrichten warten hoechstens auf einen User, von allen Absendern zusammen.
MAX_WAITING: int = 64


def send(sender_id: int, recipient_id: int, text: str) -> ChatMessage:
    """Speichert eine Nachricht an einen anderen User.

    Args:
        sender_id: Id des Absenders.
        recipient_id: Id des Empfaengers.
        text: Der Text, hoechstens CHAT_TEXT_MAX_LENGTH Zeichen (prueft der
            Serializer).

    Returns:
        Die gespeicherte Nachricht.

    Raises:
        Invalid: Man schreibt sich selbst.
        Conflict: Der Absender ignoriert den Empfaenger, oder auf diesen warten
            schon MAX_WAITING Nachrichten.
        Forbidden: Der Empfaenger ignoriert den Absender.
    """
    with transaction.atomic():
        lock_pair(sender_id, recipient_id)
        check_reachable(sender_id, recipient_id)
        _check_room(recipient_id)
        return ChatMessage.objects.create(sender_id=sender_id, recipient_id=recipient_id, text=text)


def waiting_from(user_id: int, sender_id: int) -> list[ChatMessage]:
    """Laedt, was von einem Absender auf einen User wartet, ohne es zu entfernen.

    Args:
        user_id: Id des Empfaengers.
        sender_id: Id des Absenders.

    Returns:
        Hoechstens MAX_WAITING Nachrichten, die aelteste zuerst.

    Raises:
        Invalid: Der Absender ist man selbst.
    """
    check_not_self(user_id, sender_id)
    return list(_messages(sender_id, user_id).order_by("id")[:MAX_WAITING])


def latest_per_sender(user_id: int) -> dict[int, ChatMessage]:
    """Laedt, von wem Nachrichten auf einen User warten, je mit der neuesten.

    Args:
        user_id: Id des Empfaengers.

    Returns:
        Zur Id des Absenders seine neueste wartende Nachricht; wer zuletzt
        geschrieben hat, steht zuerst.
    """
    latest_ids: QuerySet[ChatMessage, int] = (
        ChatMessage.objects.filter(recipient_id=user_id)
        .values("sender_id")
        .annotate(latest=Max("id"))
        .values_list("latest", flat=True)
    )
    messages: QuerySet[ChatMessage] = ChatMessage.objects.filter(id__in=latest_ids).order_by("-id")
    return {message.sender_id: message for message in messages}


def remove_received(user_id: int, sender_id: int, message_ids: list[int]) -> None:
    """Loescht Nachrichten, deren Empfang der Empfaenger bestaetigt.

    Laesst sich wiederholen. Ids, die es nicht (mehr) gibt oder die nicht von diesem
    Absender an diesen Empfaenger gingen, bleiben ohne Wirkung.

    Args:
        user_id: Id des Empfaengers.
        sender_id: Id des Absenders.
        message_ids: Ids der empfangenen Nachrichten.
    """
    deleted: int
    deleted, _ = _messages(sender_id, user_id).filter(id__in=message_ids).delete()
    logger.debug("%d Chatnachrichten an %d zugestellt und geloescht.", deleted, user_id)


def discard_from(user_id: int, sender_id: int) -> None:
    """Loescht alles, was von einem Absender auf einen User wartet, ohne es zuzustellen.

    Args:
        user_id: Id des Empfaengers.
        sender_id: Id des Absenders.
    """
    _messages(sender_id, user_id).delete()


def delete_all_messages() -> None:
    """Loescht alle Nachrichten aller User."""
    deleted: int
    deleted, _ = ChatMessage.objects.all().delete()
    logger.info("Alle Chatnachrichten geloescht (%d).", deleted)


def _messages(sender_id: int, recipient_id: int) -> QuerySet[ChatMessage]:
    return ChatMessage.objects.filter(sender_id=sender_id, recipient_id=recipient_id)


def _check_room(recipient_id: int) -> None:
    # Verlaesslich, weil jedes Senden den Empfaenger sperrt (lock_pair).
    if ChatMessage.objects.filter(recipient_id=recipient_id).count() >= MAX_WAITING:
        raise Conflict("Das Postfach dieses Spielers ist voll. Versuche es später noch einmal.")
