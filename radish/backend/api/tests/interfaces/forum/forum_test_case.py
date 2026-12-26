from django.test import TestCase
from rest_framework.test import APIClient

from api.domain.forum import topics
from api.tests.helpers import FORUM_ADMIN_TOKEN, PLAYER_TOKEN, TestResponse, TestToken, User, authenticate

THREAD: dict[str, str] = {"title": "Erster Zug", "description": "Worum es geht.", "content": "Der Text."}


def forum_client(name: str, token: TestToken) -> APIClient:
    """Ein Client, der mit diesem Namen und den Rollen des Tokens angemeldet ist."""
    client: APIClient = APIClient()
    authenticate(client, User.objects.create(username=name), {**token, "preferred_username": name})
    return client


class ForumTestCase(TestCase):
    """Ein Topic und drei Angemeldete: anna und bert mit "Player", forum-admin nur mit "Admin-Forum"."""

    def setUp(self) -> None:
        self.anna: APIClient = forum_client("anna", PLAYER_TOKEN)
        self.bert: APIClient = forum_client("bert", PLAYER_TOKEN)
        self.forum_admin: APIClient = forum_client("forum-admin", FORUM_ADMIN_TOKEN)
        self.topic_id: int = topics.create_topic("Strategie", "Wie man gewinnt.")["id"]
        self.threads_url: str = f"/api/forum/topics/{self.topic_id}/threads/"

    def create_thread(self, client: APIClient) -> str:
        """Legt ueber die API einen Thread an und liefert seine URL."""
        response: TestResponse = client.post(self.threads_url, THREAD, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        return f"/api/forum/threads/{response.json()['id']}/"
