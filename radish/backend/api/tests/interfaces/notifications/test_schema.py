import json
from pathlib import Path

from django.test import SimpleTestCase

from api.interfaces.social.notices import NoticeEvent
from api.tests.notification_helpers import SCHEMA_DIR, payload_validator


class NotificationPayloadSchemaTests(SimpleTestCase):
    """
    Das Schema fuer den payload der Hinweise unterscheidet die Beispiele, an denen
    auch das Frontend seinen Leser prueft.
    """

    def assert_examples(self, kind: str, valid: bool) -> None:
        """Prueft alle Beispiele aus einem Ordner.

        Args:
            kind: Name des Ordners, "valid" oder "invalid".
            valid: Ob das Schema sie annehmen muss.
        """
        examples: list[Path] = sorted((SCHEMA_DIR / "examples" / "notification-payload" / kind).glob("*.json"))
        self.assertTrue(examples)
        example: Path
        for example in examples:
            with self.subTest(example=example.name):
                self.assertEqual(payload_validator().is_valid(json.loads(example.read_text())), valid)

    def test_gueltige_beispiele_bestehen(self) -> None:
        self.assert_examples("valid", True)

    def test_ungueltige_beispiele_fallen_durch(self) -> None:
        self.assert_examples("invalid", False)

    def test_jedes_ereignis_steht_im_schema(self) -> None:
        event: NoticeEvent
        for event in NoticeEvent:
            with self.subTest(event=event):
                payload_validator().validate(
                    {"events": [{"event": event.value, "player": "Anna", "count": 1}], "omitted": 0}
                )
