import json

from django.test import SimpleTestCase

from api.domain.errors import Invalid
from api.domain.notifications.message import EventSummary, add_event, message_text

SENDER: str = "social.invitations"


class EventSummaryTests(SimpleTestCase):
    """Wie viele Ereignisse in einen Hinweis passen und was mit dem Rest geschieht."""

    def assert_deliverable(self, payload: str) -> None:
        """Prueft, dass daphne den Hinweis verschickt."""
        self.assertLessEqual(len(message_text({"sender": SENDER, "payload": payload}).encode()), 1024)

    def test_was_nicht_hineinpasst_verdraengt_die_aeltesten_und_wird_gezaehlt(self) -> None:
        payload: str = ""
        number: int
        for number in range(40):
            payload = add_event(SENDER, payload, "invitation", f'Jörg "{number}"')
            self.assert_deliverable(payload)

        summary: EventSummary = json.loads(payload)
        shown: int = len(summary["events"])
        self.assertEqual(
            [entry["player"] for entry in summary["events"]],
            [f'Jörg "{number}"' for number in range(39, 39 - shown, -1)],
        )
        self.assertGreater(shown, 5)
        self.assertEqual(shown + summary["omitted"], 40)

    def test_ein_einzelner_name_passt_immer(self) -> None:
        # Vier Byte je Zeichen und Zeichen, die zweimal maskiert werden.
        player: str
        for player in ("🥕" * 255, "\x01" * 255, '"' * 255):
            with self.subTest(player=player[0]):
                payload: str = add_event(SENDER, "", "invitation", player)
                self.assert_deliverable(payload)
                self.assertEqual(json.loads(payload)["events"][0]["player"], player[:64])

    def test_zu_langer_absender_wird_abgelehnt(self) -> None:
        with self.assertRaises(Invalid):
            add_event("x" * 1024, "", "message", "Anna")
