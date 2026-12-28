"""
Hinweise an Spieler, etwa auf eine neue Freundschaftsanfrage. Andere Subsysteme
verschicken sie mit notify, aber nur aus ihrer Interface-Schicht. Das Modul kennt
kein anderes Subsystem.

Nur diese Datei kennt die Tabelle, damit die Ablage austauschbar bleibt: hinein
und hinaus gehen einfache Werte, nie das Model. Der Inhalt eines Hinweises kommt
nie ins Log.
"""

import logging
from datetime import datetime, timedelta

from django.db import transaction
from django.db.models import QuerySet
from django.utils import timezone

from api.domain.errors import Invalid
from api.domain.notifications.message import NotificationDocument, add_event
from api.models.notifications import Notification

logger = logging.getLogger(__name__)

# So viele Hinweise gibt es hoechstens auf einmal.
MAX_PER_READ: int = 10
# So viele abgelaufene Hinweise raeumt ein notify hoechstens weg.
MAX_EXPIRED_PER_NOTIFY: int = 100


def notify(sender: str, receiver: int, valid_duration: timedelta, event: str, player: str) -> None:
    """Weist einen Spieler auf ein Ereignis hin.

    Je Absender wartet hoechstens ein Hinweis auf einen Empfaenger: Gibt es ihn
    schon, kommt das Ereignis dort hinzu (add_event), und er gilt ab jetzt neu. Ist
    der Empfaenger nicht verbunden, wartet der Hinweis bis zum Ende seiner
    Gueltigkeit. Raeumt nebenbei abgelaufene Hinweise aller Empfaenger weg, sonst
    blieben die von Spielern liegen, die nie wiederkommen.

    Sperrt den Hinweis bis zum Ende der Transaktion. Der Aufruf gehoert deshalb an
    deren Ende; wer darin mehrere Empfaenger hinweist, geht nach aufsteigender Id vor.

    Args:
        sender: Das Subsystem oder die Komponente, die den Hinweis verschickt,
            z.B. "social.chat"; nie ein Spieler (ADR 7).
        receiver: Id des Empfaengers (Player.id). Ob es ihn gibt, wird nicht geprueft.
        valid_duration: Wie lange der Hinweis ab jetzt zugestellt werden darf.
        event: Was geschah, z.B. "message"; steht im Schema des payload.
        player: Name des Spielers, der es getan hat.

    Raises:
        Invalid: valid_duration ist nicht positiv, oder sender und event sind
            zusammen zu lang (MAX_MESSAGE_BYTES).
    """
    if valid_duration <= timedelta(0):
        raise Invalid("Die Gültigkeitsdauer muss positiv sein.")
    now: datetime = timezone.now()
    with transaction.atomic():
        waiting: Notification = _lock_or_create(sender, receiver, now)
        known: str = waiting.payload if waiting.valid_until > now else ""
        waiting.payload = add_event(sender, known, event, player)
        waiting.valid_until = now + valid_duration
        waiting.save(update_fields=["payload", "valid_until"])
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
    return [{"sender": entry.sender, "payload": entry.payload} for entry in taken]


def clear_notifications(receiver: int) -> None:
    """Loescht alle Hinweise eines Spielers, ohne sie zuzustellen.

    Args:
        receiver: Id des Empfaengers (Player.id).
    """
    Notification.objects.filter(receiver=receiver).delete()


def _lock_or_create(sender: str, receiver: int, now: datetime) -> Notification:
    # INSERT ... ON CONFLICT DO UPDATE: das Update aendert nichts, sperrt aber die
    # vorhandene Zeile. get_or_create scheiterte, wenn der Empfaenger sie zwischen
    # seinen beiden Abfragen entnimmt. Eine neue Zeile gilt bis zum Speichern als
    # abgelaufen.
    Notification.objects.bulk_create(
        [Notification(sender=sender, receiver=receiver, valid_until=now, payload="")],
        update_conflicts=True,
        unique_fields=["receiver", "sender"],
        update_fields=["sender"],
    )
    return Notification.objects.get(sender=sender, receiver=receiver)


def _take(entries: QuerySet[Notification], limit: int) -> list[Notification]:
    # skip_locked: was eine andere Transaktion gerade entnimmt, gehoert ihr.
    taken: list[Notification] = list(entries.select_for_update(skip_locked=True).order_by("id")[:limit])
    Notification.objects.filter(id__in=[entry.id for entry in taken]).delete()
    return taken
