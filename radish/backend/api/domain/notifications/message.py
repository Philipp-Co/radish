"""
Die Form eines Hinweises: was der Empfaenger bekommt, wie Ereignisse darin
zusammengefasst werden und wie gross er sein darf. Der payload folgt
schema/notification-payload.schema.json. Die Tabelle kennt nur notifications.py.
"""

from json import dumps, loads
from typing import TypedDict

from api.domain.errors import Invalid

# So gross darf ein Hinweis als Nachricht (message_text) hoechstens sein. Daphne
# verschickt nichts Groesseres (--websocket-max-message-size in
# docker/backend/entrypoint.sh, gilt in beide Richtungen).
MAX_MESSAGE_BYTES: int = 1024
# Ungekuerzt (255 Zeichen) koennte schon ein einzelner Name MAX_MESSAGE_BYTES
# ueberschreiten.
MAX_PLAYER_LENGTH: int = 64


class NotificationDocument(TypedDict):
    """Ein Hinweis, wie ihn der Empfaenger bekommt; der Text in payload ist das JSON einer EventSummary."""

    sender: str
    payload: str


class EventEntry(TypedDict):
    """Was ein Spieler getan hat und wie oft."""

    event: str
    player: str
    count: int


class EventSummary(TypedDict):
    """Was seit der letzten Zustellung geschah, das juengste zuerst; omitted zaehlt, was nicht hineinpasste."""

    events: list[EventEntry]
    omitted: int


def message_text(document: NotificationDocument) -> str:
    """Wandelt einen Hinweis in den Text um, den der Empfaenger bekommt.

    Args:
        document: Der Hinweis aus read_notifications.

    Returns:
        JSON mit sender und payload; Umlaute stehen unveraendert darin, weil sie
        als Escape sechs statt zwei Byte braeuchten.
    """
    return dumps(document, ensure_ascii=False)


def add_event(sender: str, payload: str, event: str, player: str) -> str:
    """Nimmt ein Ereignis in den payload eines Hinweises auf.

    Dasselbe Ereignis desselben Spielers erhoeht nur dessen Anzahl. Passt nicht
    alles in eine Nachricht, fallen die aeltesten Eintraege heraus und zaehlen
    in omitted.

    Args:
        sender: Der Absender des Hinweises; seine Laenge zaehlt mit.
        payload: Der bisherige payload, leer bei einem neuen Hinweis.
        event: Was geschah; wird nicht gedeutet.
        player: Name des Spielers, wird auf MAX_PLAYER_LENGTH Zeichen gekuerzt.

    Returns:
        Der neue payload, mit diesem Ereignis an erster Stelle.

    Raises:
        Invalid: sender und event sind so lang, dass schon dieses Ereignis allein
            nicht hineinpasst.
    """
    summary: EventSummary = {"events": [], "omitted": 0}
    if payload:
        summary = loads(payload)
    newest: EventEntry = {"event": event, "player": player[:MAX_PLAYER_LENGTH], "count": 1}
    others: list[EventEntry] = []
    entry: EventEntry
    for entry in summary["events"]:
        if (entry["event"], entry["player"]) == (newest["event"], newest["player"]):
            newest["count"] += entry["count"]
        else:
            others.append(entry)
    return _fitting_payload(sender, {"events": [newest, *others], "omitted": summary["omitted"]})


def _fitting_payload(sender: str, summary: EventSummary) -> str:
    payload: str = dumps(summary, ensure_ascii=False)
    if len(message_text({"sender": sender, "payload": payload}).encode()) <= MAX_MESSAGE_BYTES:
        return payload
    if len(summary["events"]) == 1:
        raise Invalid("Der Hinweis ist zu lang.")
    oldest: EventEntry = summary["events"][-1]
    return _fitting_payload(
        sender, {"events": summary["events"][:-1], "omitted": summary["omitted"] + oldest["count"]}
    )
