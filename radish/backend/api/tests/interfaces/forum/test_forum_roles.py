from rest_framework import status
from rest_framework.test import APIClient

from api.tests.helpers import ADMIN_TOKEN, FORUM_ADMIN_TOKEN, PLAYER_TOKEN, TestToken
from api.tests.interfaces.forum.forum_test_case import ForumTestCase, forum_client

TOPICS_URL: str = "/api/forum/topics/"


class ForumRoleTests(ForumTestCase):
    """Ins Forum kommt, wer "Player" oder "Admin-Forum" hat, und nur ueber das Frontend (ADR 2)."""

    def test_admin_forum_allein_genuegt_zum_mitschreiben(self) -> None:
        thread_url: str = self.create_thread(self.forum_admin)

        response_code: int = self.forum_admin.post(f"{thread_url}posts/", {"content": "Willkommen."}).status_code

        self.assertEqual(response_code, status.HTTP_201_CREATED)
        self.assertEqual(self.anna.get(thread_url).json()["author_name"], "forum-admin")

    def test_admin_forum_oeffnet_nicht_den_spielerbereich(self) -> None:
        self.assertEqual(self.forum_admin.get("/api/client/games/").status_code, status.HTTP_403_FORBIDDEN)

    def test_ohne_eine_der_beiden_rollen_kein_zugang(self) -> None:
        foreign_player: TestToken = {**PLAYER_TOKEN, "azp": "radish-backend"}
        foreign_admin: TestToken = {**FORUM_ADMIN_TOKEN, "azp": "radish-game-server"}
        name: str
        token: TestToken
        for name, token in (("radish-admin", ADMIN_TOKEN), ("dienst", foreign_player), ("dienst-2", foreign_admin)):
            with self.subTest(name=name):
                self.assertEqual(
                    forum_client(name, token).get(TOPICS_URL).status_code, status.HTTP_403_FORBIDDEN
                )

    def test_ohne_anmeldung_kein_zugang(self) -> None:
        self.assertEqual(APIClient().get(TOPICS_URL).status_code, status.HTTP_401_UNAUTHORIZED)
