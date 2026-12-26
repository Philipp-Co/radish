"""
Hinweise an Spieler, etwa auf eine neue Freundschaftsanfrage. Andere Subsysteme
verschicken sie mit notify, aber nur aus ihrer Interface-Schicht. Das Modul kennt
kein anderes Subsystem.

Nur diese Datei kennt die Tabelle, damit die Ablage austauschbar bleibt: hinein
und hinaus gehen einfache Werte, nie das Model. Der Inhalt eines Hinweises kommt
nie ins Log.
"""

import logging
from datetime import datetime, timedelta, timezone as datetime_timezone
from json import dumps
from typing import TypedDict

from django.db import transaction
from django.db.models import QuerySet
from django.utils import timezone

from api.domain.errors import Invalid
from api.models.notifications import Notification

logger = logging.getLogger(__name__)

# So viele Hinweise gibt es hoechstens auf einmal.
MAX_PER_READ: int = 10
# So viele abgelaufene Hinweise raeumt ein notify hoechstens weg.
MAX_EXPIRED_PER_NOTIFY: int = 100
# So gross darf ein Hinweis als Nachricht (message_text) hoechstens sein. Daphne
# verschickt nichts Groesseres (--websocket-max-message-size in
# docker/backend/entrypoint.sh, gilt in beide Richtungen).
MAX_MESSAGE_BYTES: int = 1024


class NotificationDocument(TypedDict):
    """Ein Hinweis, wie ihn der Empfaenger bekommt; created_at ist der Zeitpunkt des Verschickens."""

    sender: str
    created_at: datetime
    payload: str


def notify(sender: str, receiver: int, valid_duration: timedelta, payload: str) -> None:
    """Legt einen Hinweis fuer einen Spieler ab.

    Ist der Empfaenger nicht verbunden, wartet der Hinweis bis zum Ende seiner
    Gueltigkeit. Raeumt nebenbei abgelaufene Hinweise aller Empfaenger weg, sonst
    blieben die von Spielern liegen, die nie wiederkommen.

    Args:
        sender: Das Subsystem oder die Komponente, die den Hinweis verschickt,
            z.B. "social.chat"; nie ein Spieler (ADR 7).
        receiver: Id des Empfaengers (Player.id). Ob es ihn gibt, wird nicht geprueft.
        valid_duration: Wie lange der Hinweis ab jetzt zugestellt werden darf.
        payload: Der Inhalt, auch wer was getan hat; das Modul wertet ihn nicht aus.

    Raises:
        Invalid: valid_duration ist nicht positiv, oder sender und payload sind
            zusammen zu lang (MAX_MESSAGE_BYTES).
    """
    if valid_duration <= timedelta(0):
        raise Invalid("Die Gültigkeitsdauer muss positiv sein.")
    _check_deliverable(sender, payload)
    now: datetime = timezone.now()
    with transaction.atomic():
        Notification.objects.create(
            sender=sender, receiver=receiver, valid_until=now + valid_duration, payload=payload
        )
        _take(Notification.objects.filter(valid_until__lte=now), MAX_EXPIRED_PER_NOTIFY)
    logger.debug("Hinweis an %d abgelegt.", receiver)


def read_notifications(receiver: int) -> list[NotificationDocument]:
    """Entnimmt die naechsten Hinweise eines Spielers; danach sind sie geloescht.

    Zwei gleichzeitige Aufrufe warten nicht aufeinander und bekommen nie
    denselben Hinweis.

    Args:
        receiver: Id des Empfaengers (Player.id).

    Returns:
        Hoechstens MAX_PER_READ gueltige Hinweise, der aelteste zuerst; der Rest
        kommt beim naechsten Aufruf.
    """
    waiting: QuerySet[Notification] = Notification.objects.filter(receiver=receiver, valid_until__gt=timezone.now())
    with transaction.atomic():
        taken: list[Notification] = _take(waiting, MAX_PER_READ)
    if taken:
        logger.debug("%d Hinweise von %d entnommen.", len(taken), receiver)
    return [
        {"sender": entry.sender, "created_at": entry.created_at, "payload": entry.payload} for entry in taken
    ]


def clear_notifications(receiver: int) -> None:
    """Loescht alle Hinweise eines Spielers, ohne sie zuzustellen.

    Args:
        receiver: Id des Empfaengers (Player.id).
    """
    Notification.objects.filter(receiver=receiver).delete()


def message_text(document: NotificationDocument) -> str:
    """Wandelt einen Hinweis in den Text um, den der Empfaenger bekommt.

    Args:
        document: Der Hinweis aus read_notifications.

    Returns:
        JSON mit sender, created_at (ISO 8601) und payload; Umlaute stehen
        unveraendert darin, weil sie als Escape sechs statt zwei Byte braeuchten.
    """
    return dumps({**document, "created_at": document["created_at"].isoformat()}, ensure_ascii=False)


def _check_deliverable(sender: str, payload: str) -> None:
    # Der laengste Zeitstempel: ohne Mikrosekunden waere er kuerzer.
    longest: datetime = datetime.max.replace(tzinfo=datetime_timezone.utc)
    message: str = message_text({"sender": sender, "created_at": longest, "payload": payload})
    if len(message.encode()) > MAX_MESSAGE_BYTES:
        raise Invalid("Der Hinweis ist zu lang.")


def _take(entries: QuerySet[Notification], limit: int) -> list[Notification]:
    # skip_locked: was eine andere Transaktion gerade entnimmt, gehoert ihr.
    taken: list[Notification] = list(entries.select_for_update(skip_locked=True).order_by("id")[:limit])
    Notification.objects.filter(id__in=[entry.id for entry in taken]).delete()
    return taken
