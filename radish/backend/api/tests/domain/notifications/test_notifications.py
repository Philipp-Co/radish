import json
import threading
from collections.abc import Callable
from datetime import timedelta
from unittest import mock

from django.db import connection, transaction
from django.test import TestCase, TransactionTestCase
from django.utils import timezone

from api.domain.errors import Invalid
from api.domain.notifications import notifications
from api.models.notifications import Notification

ANNA: int = 1
# Groesser als 32 Bit: der Typ muss jede Player.id fassen.
BERT: int = 2**40
HOUR: timedelta = timedelta(hours=1)
CHAT: str = "social.chat"


def read(receiver: int) -> list[tuple[str, list[tuple[str, str, int]]]]:
    """Entnimmt die naechsten Hinweise.

    Args:
        receiver: Id des Empfaengers.

    Returns:
        Je Hinweis der Absender und seine Ereignisse (event, player, count), in der
        Reihenfolge der Zustellung.
    """
    return [
        (
            document["sender"],
            [(entry["event"], entry["player"], entry["count"]) for entry in json.loads(document["payload"])["events"]],
        )
        for document in notifications.read_notifications(receiver)
    ]


def senders(receiver: int) -> list[str]:
    """Entnimmt die naechsten Hinweise und liefert nur ihre Absender.

    Args:
        receiver: Id des Empfaengers.

    Returns:
        Die Absender in der Reihenfolge der Zustellung.
    """
    return [sender for sender, _ in read(receiver)]


class NotificationTests(TestCase):
    """Ablegen, Zusammenfassen, Entnehmen, Ablaufen und Verwerfen von Hinweisen."""

    def test_hinweis_erreicht_nur_seinen_empfaenger_und_nur_einmal(self) -> None:
        notifications.notify(CHAT, BERT, HOUR, "message", "Anna")

        self.assertEqual(read(ANNA), [])
        self.assertEqual(read(BERT), [(CHAT, [("message", "Anna", 1)])])
        self.assertEqual(read(BERT), [])

    def test_je_absender_wartet_ein_hinweis_mit_allen_ereignissen(self) -> None:
        event: str
        player: str
        for event, player in (("request", "Anna"), ("request", "Carl"), ("confirmed", "Anna"), ("request", "Anna")):
            notifications.notify("social.friends", BERT, HOUR, event, player)
        notifications.notify(CHAT, BERT, HOUR, "message", "Anna")

        self.assertEqual(
            read(BERT),
            [
                ("social.friends", [("request", "Anna", 2), ("confirmed", "Anna", 1), ("request", "Carl", 1)]),
                (CHAT, [("message", "Anna", 1)]),
            ],
        )

    def test_nach_dem_zustellen_beginnt_die_zaehlung_neu(self) -> None:
        notifications.notify(CHAT, BERT, HOUR, "message", "Anna")
        read(BERT)
        notifications.notify(CHAT, BERT, HOUR, "message", "Anna")

        self.assertEqual(read(BERT), [(CHAT, [("message", "Anna", 1)])])

    def test_das_juengste_ereignis_verlaengert_den_ganzen_hinweis(self) -> None:
        notifications.notify(CHAT, BERT, HOUR, "message", "Anna")
        with mock.patch("django.utils.timezone.now", return_value=timezone.now() + HOUR / 2):
            notifications.notify(CHAT, BERT, HOUR, "message", "Carl")

        with mock.patch("django.utils.timezone.now", return_value=timezone.now() + HOUR * 1.25):
            self.assertEqual(read(BERT), [(CHAT, [("message", "Carl", 1), ("message", "Anna", 1)])])

    def test_abgelaufene_ereignisse_kehren_mit_einem_neuen_nicht_zurueck(self) -> None:
        notifications.notify(CHAT, BERT, HOUR, "message", "Anna")

        with mock.patch("django.utils.timezone.now", return_value=timezone.now() + HOUR):
            notifications.notify(CHAT, BERT, HOUR, "message", "Carl")
            self.assertEqual(read(BERT), [(CHAT, [("message", "Carl", 1)])])

    def test_hoechstens_zehn_auf_einmal_der_aelteste_zuerst(self) -> None:
        number: int
        for number in range(11):
            notifications.notify(str(number), BERT, HOUR, "message", "Anna")

        self.assertEqual(senders(BERT), [str(number) for number in range(10)])
        self.assertEqual(senders(BERT), ["10"])

    def test_abgelaufenes_wird_nicht_zugestellt_und_beim_naechsten_ablegen_entfernt(self) -> None:
        notifications.notify("alt", BERT, HOUR, "message", "Anna")

        with mock.patch("django.utils.timezone.now", return_value=timezone.now() + HOUR):
            self.assertEqual(read(BERT), [])
            notifications.notify("neu", ANNA, HOUR, "message", "Bert")

        self.assertEqual([entry.sender for entry in Notification.objects.all()], ["neu"])

    def test_ohne_positive_dauer_wird_nichts_abgelegt(self) -> None:
        with self.assertRaises(Invalid):
            notifications.notify(CHAT, BERT, timedelta(0), "message", "Anna")

        self.assertFalse(Notification.objects.exists())

    def test_verwerfen_trifft_nur_den_genannten_empfaenger(self) -> None:
        notifications.notify("bleibt", ANNA, HOUR, "message", "Bert")
        notifications.notify("geht", BERT, HOUR, "message", "Anna")

        notifications.clear_notifications(BERT)

        self.assertEqual(senders(BERT), [])
        self.assertEqual(senders(ANNA), ["bleibt"])


class NotificationRaceTests(TransactionTestCase):
    """Verbindungen, die gleichzeitig verschicken und entnehmen."""

    def start(self, action: Callable[[], None]) -> threading.Thread:
        """Fuehrt eine Aktion in einem Thread mit eigener Datenbankverbindung aus."""

        def run() -> None:
            try:
                action()
            finally:
                connection.close()

        thread: threading.Thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def finish(self, thread: threading.Thread) -> None:
        """Wartet auf einen Thread; er darf nicht haengen."""
        thread.join(timeout=10)
        self.assertFalse(thread.is_alive())

    def test_gleichzeitiges_entnehmen_liefert_jeden_hinweis_nur_einmal(self) -> None:
        number: int
        for number in range(12):
            notifications.notify(str(number), BERT, HOUR, "message", "Anna")
        second: list[str] = []

        # Die erste Transaktion bleibt offen, waehrend die zweite liest: sie darf
        # weder warten noch die gesperrten Hinweise bekommen.
        with transaction.atomic():
            first: list[str] = senders(BERT)
            self.finish(self.start(lambda: second.extend(senders(BERT))))

        self.assertEqual(first, [str(number) for number in range(10)])
        self.assertEqual(second, ["10", "11"])

    def test_entnehmen_wartet_nicht_auf_ein_laufendes_verschicken(self) -> None:
        notifications.notify(CHAT, BERT, HOUR, "message", "Anna")
        meanwhile: list[str] = []

        with transaction.atomic():
            notifications.notify(CHAT, BERT, HOUR, "message", "Carl")
            self.finish(self.start(lambda: meanwhile.extend(senders(BERT))))

        self.assertEqual(meanwhile, [])
        self.assertEqual(read(BERT), [(CHAT, [("message", "Carl", 1), ("message", "Anna", 1)])])

    def test_beim_gleichzeitigen_verschicken_und_entnehmen_geht_nichts_verloren(self) -> None:
        delivered: list[int] = []

        def send() -> None:
            for _ in range(50):
                notifications.notify(CHAT, BERT, HOUR, "message", "Anna")

        def deliver() -> None:
            delivered.extend(entry[2] for _, entries in read(BERT) for entry in entries)

        writers: list[threading.Thread] = [self.start(send) for _ in range(4)]
        while any(writer.is_alive() for writer in writers):
            deliver()
        deliver()

        self.assertEqual(sum(delivered), 200)
