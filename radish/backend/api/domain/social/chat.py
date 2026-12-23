"""
Chatnachrichten. Nur diese Datei kennt ihre Tabelle, damit die Ablage
austauschbar bleibt. Der Text einer Nachricht kommt nie ins Log.
"""

import logging

from django.db.models import Case, F, Max, Q, QuerySet, When

from api.domain.social.ignoring import check_reachable
from api.domain.social.users import between, check_not_self, ensure_users
from api.models.social import ChatMessage

logger = logging.getLogger(__name__)

# So viele Eintraege gibt es hoechstens auf einmal; aeltere holt man mit "before".
PAGE_SIZE: int = 20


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
        Conflict: Der Absender ignoriert den Empfaenger.
        Forbidden: Der Empfaenger ignoriert den Absender.
    """
    check_reachable(sender_id, recipient_id)
    ensure_users(sender_id, recipient_id)
    return ChatMessage.objects.create(sender_id=sender_id, recipient_id=recipient_id, text=text)


def messages_between(user_id: int, other_id: int, before: int | None = None) -> list[ChatMessage]:
    """Laedt einen Abschnitt des Gespraechs zweier User.

    Args:
        user_id: Id des lesenden Users.
        other_id: Id des anderen.
        before: Nur Nachrichten vor dieser Id; ohne Angabe die neuesten.

    Returns:
        Hoechstens PAGE_SIZE Nachrichten, die neueste zuerst.

    Raises:
        Invalid: Der andere ist man selbst.
    """
    check_not_self(user_id, other_id)
    messages: QuerySet[ChatMessage] = ChatMessage.objects.filter(between(user_id, other_id))
    if before is not None:
        messages = messages.filter(id__lt=before)
    return list(messages.order_by("-id")[:PAGE_SIZE])


def latest_per_partner(user_id: int, before: int | None = None) -> dict[int, ChatMessage]:
    """Laedt die Gespraeche eines Users, je mit der letzten Nachricht.

    Args:
        user_id: Id des Users.
        before: Nur Gespraeche, deren letzte Nachricht vor dieser Id liegt.

    Returns:
        Zur Id des anderen die letzte Nachricht; hoechstens PAGE_SIZE
        Gespraeche, das neueste zuerst.
    """
    older: Q = Q() if before is None else Q(latest__lt=before)
    latest_ids: QuerySet[ChatMessage, int] = (
        ChatMessage.objects.filter(Q(sender_id=user_id) | Q(recipient_id=user_id))
        .values(partner=Case(When(sender_id=user_id, then=F("recipient_id")), default=F("sender_id")))
        .annotate(latest=Max("id"))
        .filter(older)
        .order_by("-latest")
        .values_list("latest", flat=True)
    )
    messages: QuerySet[ChatMessage] = ChatMessage.objects.filter(id__in=list(latest_ids[:PAGE_SIZE])).order_by("-id")
    return {
        message.recipient_id if message.sender_id == user_id else message.sender_id: message for message in messages
    }


def delete_all_messages() -> None:
    """Loescht alle Nachrichten aller User."""
    deleted: int
    deleted, _ = ChatMessage.objects.all().delete()
    logger.info("Alle Chatnachrichten geloescht (%d).", deleted)
