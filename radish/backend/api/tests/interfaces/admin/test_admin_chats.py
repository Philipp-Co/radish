from rest_framework import status
from rest_framework.test import APIClient

from api.domain.social import chat
from api.models.social import ChatMessage
from api.tests.helpers import ADMIN_TOKEN, TestResponse, User, authenticate
from api.tests.social_test_case import SocialTestCase

ADMIN_CHATS: str = "/api/admin/chats/"


class AdminChatTests(SocialTestCase):
    """Alle Chatnachrichten auf einmal loeschen darf nur ein Admin; lesen kann er sie nicht."""

    def setUp(self) -> None:
        super().setUp()
        chat.send(self.anna.id, self.bert.id, "streng geheim")
        chat.send(self.bert.id, self.anna.id, "auch geheim")
        self.as_admin: APIClient = APIClient()
        authenticate(self.as_admin, User.objects.create(username="admin"), ADMIN_TOKEN)

    def test_admin_loescht_alle_nachrichten_ohne_text_im_log(self) -> None:
        response: TestResponse
        with self.assertLogs("api.domain.social", "DEBUG") as logs:
            response = self.as_admin.delete(ADMIN_CHATS)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(ChatMessage.objects.exists())
        self.assertEqual(len(logs.output), 1)
        self.assertIn("(2)", logs.output[0])
        self.assertNotIn("geheim", logs.output[0])

    def test_spieler_darf_nicht_loeschen(self) -> None:
        self.assertEqual(self.as_anna.delete(ADMIN_CHATS).status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(ChatMessage.objects.count(), 2)

    def test_admin_kann_nicht_lesen(self) -> None:
        self.assertEqual(self.as_admin.get(ADMIN_CHATS).status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
