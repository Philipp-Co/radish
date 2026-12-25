import threading
from datetime import datetime, timedelta
from unittest import mock

from django.db import connection, transaction
from django.test import TestCase, TransactionTestCase
from django.utils import timezone

from api.domain.errors import Invalid
from api.domain.notifications import notifications
from api.domain.notifications.notifications import NotificationDocument
from api.models.notifications import Notification

ANNA: int = 1
# Groesser als 32 Bit: der Typ muss jede Player.id fassen.
BERT: int = 2**40
HOUR: timedelta = timedelta(hours=1)


def payloads(receiver: int) -> list[str]:
    """Entnimmt die naechsten Hinweise und liefert nur ihren Inhalt.

    Args:
        receiver: Id des Empfaengers.

    Returns:
        Die Inhalte in der Reihenfolge der Zustellung.
    """
    return [entry["payload"] for entry in notifications.read_notifications(receiver)]


class NotificationTests(TestCase):
    """Ablegen, Entnehmen, Ablaufen und Verwerfen von Hinweisen."""

    def test_hinweis_erreicht_nur_seinen_empfaenger_und_nur_einmal(self) -> None:
        before: datetime = timezone.now()
        notifications.notify("Anna", BERT, HOUR, "Hallo")

        self.assertEqual(notifications.read_notifications(ANNA), [])
        received: list[NotificationDocument] = notifications.read_notifications(BERT)
        self.assertEqual([(entry["sender"], entry["payload"]) for entry in received], [("Anna", "Hallo")])
        self.assertGreaterEqual(received[0]["created_at"], before)
        self.assertEqual(notifications.read_notifications(BERT), [])

    def test_hoechstens_zehn_auf_einmal_der_aelteste_zuerst(self) -> None:
        number: int
        for number in range(11):
            notifications.notify("Anna", BERT, HOUR, str(number))

        self.assertEqual(payloads(BERT), [str(number) for number in range(10)])
        self.assertEqual(payloads(BERT), ["10"])

    def test_abgelaufenes_wird_nicht_zugestellt_und_beim_naechsten_ablegen_entfernt(self) -> None:
        notifications.notify("Anna", BERT, HOUR, "alt")

        with mock.patch("django.utils.timezone.now", return_value=timezone.now() + HOUR):
            self.assertEqual(payloads(BERT), [])
            notifications.notify("Bert", ANNA, HOUR, "neu")

        self.assertEqual([entry.payload for entry in Notification.objects.all()], ["neu"])

    def test_ohne_positive_dauer_wird_nichts_abgelegt(self) -> None:
        with self.assertRaises(Invalid):
            notifications.notify("Anna", BERT, timedelta(0), "Hallo")

        self.assertFalse(Notification.objects.exists())

    def test_was_nicht_in_eine_nachricht_passt_wird_abgelehnt(self) -> None:
        # Umlaute, Anfuehrungszeichen und Umbrueche zaehlen so, wie sie verschickt werden.
        text: str = 'Grüße, "Anna"\n'
        created_at: datetime = datetime.fromisoformat("2026-12-25T10:15:00.123456+00:00")
        message: str = notifications.message_text({"sender": "Jörg", "created_at": created_at, "payload": text})
        longest: str = text + "x" * (notifications.MAX_MESSAGE_BYTES - len(message.encode()))

        notifications.notify("Jörg", BERT, HOUR, longest)
        with self.assertRaises(Invalid):
            notifications.notify("Jörg", BERT, HOUR, longest + "x")

        received: list[NotificationDocument] = notifications.read_notifications(BERT)
        self.assertEqual([entry["payload"] for entry in received], [longest])
        self.assertLessEqual(len(notifications.message_text(received[0]).encode()), 1024)

    def test_verwerfen_trifft_nur_den_genannten_empfaenger(self) -> None:
        notifications.notify("Bert", ANNA, HOUR, "bleibt")
        notifications.notify("Anna", BERT, HOUR, "geht")

        notifications.clear_notifications(BERT)

        self.assertEqual(payloads(BERT), [])
        self.assertEqual(payloads(ANNA), ["bleibt"])


class NotificationRaceTests(TransactionTestCase):
    """Zwei Verbindungen desselben Spielers entnehmen gleichzeitig."""

    def test_gleichzeitiges_entnehmen_liefert_jeden_hinweis_nur_einmal(self) -> None:
        number: int
        for number in range(12):
            notifications.notify("Anna", BERT, HOUR, str(number))
        second: list[str] = []

        def second_connection() -> None:
            try:
                second.extend(payloads(BERT))
            finally:
                connection.close()

        thread: threading.Thread = threading.Thread(target=second_connection, daemon=True)
        # Die erste Transaktion bleibt offen, waehrend die zweite liest: sie darf
        # weder warten noch die gesperrten Hinweise bekommen.
        with transaction.atomic():
            first: list[str] = payloads(BERT)
            thread.start()
            thread.join(timeout=5)
            self.assertFalse(thread.is_alive())

        self.assertEqual(first, [str(number) for number in range(10)])
        self.assertEqual(second, ["10", "11"])
