from rest_framework import status

from api.tests.helpers import TestResponse
from api.tests.interfaces.forum.forum_test_case import ForumTestCase


class TopicApiTests(ForumTestCase):
    """Topics liest jeder Benutzer des Forums; pflegen kann sie hier niemand."""

    def test_topics_lesen(self) -> None:
        topic: dict[str, object] = {
            "id": self.topic_id, "name": "Strategie", "description": "Wie man gewinnt.", "open_thread_count": 1
        }
        self.create_thread(self.anna)

        self.assertEqual(self.bert.get("/api/forum/topics/").json(), {"topics": [topic]})
        self.assertEqual(self.bert.get(f"/api/forum/topics/{self.topic_id}/").json(), topic)

    def test_unbekanntes_topic(self) -> None:
        response: TestResponse = self.anna.get(f"/api/forum/topics/{self.topic_id + 1}/")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(response.json(), {"detail": "Dieses Topic gibt es nicht."})

    def test_hier_pflegt_sie_auch_ein_forum_admin_nicht(self) -> None:
        self.assertEqual(self.forum_admin.post("/api/forum/topics/").status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        self.assertEqual(
            self.forum_admin.delete(f"/api/forum/topics/{self.topic_id}/").status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )
