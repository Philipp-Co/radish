import json
from datetime import timedelta
from unittest import mock

from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from api.domain.errors import Invalid
from api.models import GameServer, Player
from api.models.notifications import Notification
from api.models.social import ChatMessage
from api.tests.helpers import TestResponse
from api.tests.notification_helpers import payload_validator
from api.tests.social_test_case import SocialTestCase


class SocialNoticeTests(SocialTestCase):
    """Wer angeschrieben, angefragt, bestaetigt oder eingeladen wird, bekommt genau einen Hinweis."""

    def setUp(self) -> None:
        super().setUp()
        GameServer.objects.create(name="server", address="10.0.0.1", port=7000)

    def send(self, client: APIClient, other: Player) -> TestResponse:
        """Schreibt dem anderen eine Nachricht."""
        return client.post(f"/api/client/chats/{other.identifier}/", {"text": "streng geheim"}, format="json")

    def invite(self, client: APIClient, other: Player) -> TestResponse:
        """Laedt den anderen zu einem Spiel ein."""
        return client.post("/api/client/invitations/", {"identifier": other.identifier}, format="json")

    def assert_only_notice(
        self, sender: str, receiver: Player, events: list[tuple[str, str, int]], valid: timedelta
    ) -> None:
        """Prueft, dass genau dieser Hinweis wartet und dem Schema folgt, und entfernt ihn.

        Args:
            sender: Der erwartete Absender.
            receiver: Der erwartete Empfaenger.
            events: Die erwarteten Ereignisse als (event, player, count), das juengste zuerst.
            valid: Wie lange der Hinweis ab jetzt etwa gelten soll.
        """
        notice: Notification = Notification.objects.get()
        self.assertEqual((notice.sender, notice.receiver), (sender, receiver.id))
        payload_validator().validate(json.loads(notice.payload))
        self.assertEqual(
            json.loads(notice.payload),
            {
                "events": [{"event": event, "player": player, "count": count} for event, player, count in events],
                "omitted": 0,
            },
        )
        self.assertAlmostEqual(notice.valid_until - timezone.now(), valid, delta=timedelta(seconds=10))
        notice.delete()

    def test_nachricht_weist_den_empfaenger_ohne_ihren_text_hin(self) -> None:
        self.send(self.as_anna, self.bert)

        self.assert_only_notice("social.chat", self.bert, [("message", "anna", 1)], timedelta(minutes=1))

    def test_nachrichten_mehrerer_spieler_ergeben_einen_hinweis(self) -> None:
        as_carl: APIClient = self.client_for(self.create_player("carl"))
        self.send(self.as_anna, self.bert)
        self.send(self.as_anna, self.bert)
        self.send(as_carl, self.bert)

        self.assert_only_notice(
            "social.chat", self.bert, [("message", "carl", 1), ("message", "anna", 2)], timedelta(minutes=1)
        )

    def test_einladung_weist_den_eingeladenen_hin(self) -> None:
        self.invite(self.as_anna, self.bert)

        self.assert_only_notice("social.invitations", self.bert, [("invitation", "anna", 1)], timedelta(minutes=15))

    def test_nur_neue_anfrage_und_erste_bestaetigung_loesen_einen_hinweis_aus(self) -> None:
        self.befriend(self.as_anna, self.bert)
        self.befriend(self.as_anna, self.bert)
        self.assert_only_notice("social.friends", self.bert, [("request", "anna", 1)], timedelta(days=1))

        self.befriend(self.as_bert, self.anna)
        self.befriend(self.as_bert, self.anna)
        self.assert_only_notice("social.friends", self.anna, [("confirmed", "bert", 1)], timedelta(days=1))

    def test_wer_ignoriert_wird_loest_keinen_hinweis_aus(self) -> None:
        self.ignore(self.as_bert, self.anna)

        response: TestResponse
        for response in (
            self.send(self.as_anna, self.bert),
            self.befriend(self.as_anna, self.bert),
            self.invite(self.as_anna, self.bert),
        ):
            self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(Notification.objects.exists())

    def test_auch_der_laengste_name_passt_in_jeden_hinweis(self) -> None:
        # Vier Byte je Zeichen, so lang wie Player.name hoechstens sein darf.
        carl: Player = self.create_player("carl")
        carl.name = "🥕" * 255
        carl.save()
        as_carl: APIClient = self.client_for(carl)
        self.befriend(self.as_bert, carl)

        self.assertEqual(self.send(as_carl, self.anna).status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.befriend(as_carl, self.anna).status_code, status.HTTP_200_OK)
        self.assertEqual(self.befriend(as_carl, self.bert).data, {"status": "friends"})
        self.assertEqual(self.invite(as_carl, self.anna).status_code, status.HTTP_201_CREATED)

    def test_ohne_hinweis_wird_auch_die_nachricht_nicht_gespeichert(self) -> None:
        with mock.patch("api.interfaces.social.notices.notify", side_effect=Invalid("zu lang")):
            self.assertEqual(self.send(self.as_anna, self.bert).status_code, status.HTTP_400_BAD_REQUEST)

        self.assertFalse(ChatMessage.objects.exists())
