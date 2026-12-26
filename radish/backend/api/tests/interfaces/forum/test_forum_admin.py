from rest_framework import status
from rest_framework.test import APIClient

from api.models.forum import Post, Thread, Topic
from api.tests.helpers import ADMIN_TOKEN, TestResponse
from api.tests.interfaces.forum.forum_test_case import THREAD, ForumTestCase, forum_client

ADMIN_URL: str = "/api/forum/admin/"
TOPICS_URL: str = f"{ADMIN_URL}topics/"
TOPIC: dict[str, str] = {"name": "Armeen", "description": "Was man aufstellt."}


class ForumAdminTests(ForumTestCase):
    """Topics pflegen, Threads schliessen und Fremdes loeschen darf nur, wer "Admin-Forum" hat."""

    def setUp(self) -> None:
        super().setUp()
        self.thread_url: str = self.create_thread(self.anna)
        self.thread_id: int = self.anna.get(self.thread_url).json()["id"]
        self.post_id: int = self.anna.post(f"{self.thread_url}posts/", {"content": "Ja."}).json()["id"]

    def test_admin_pflegt_topics(self) -> None:
        created: TestResponse = self.forum_admin.post(TOPICS_URL, TOPIC, format="json")
        url: str = f"{TOPICS_URL}{created.json()['id']}/"
        changed: TestResponse = self.forum_admin.put(url, {**TOPIC, "name": "Truppen"}, format="json")

        self.assertEqual(created.status_code, status.HTTP_201_CREATED)
        self.assertEqual(created.json(), {"id": created.json()["id"], **TOPIC, "open_thread_count": 0})
        self.assertEqual(changed.json(), {**created.json(), "name": "Truppen"})
        self.assertEqual(self.forum_admin.delete(url).status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(list(Topic.objects.values_list("id", flat=True)), [self.topic_id])

    def test_topic_loeschen_nimmt_alles_darunter_mit(self) -> None:
        self.assertEqual(
            self.forum_admin.delete(f"{TOPICS_URL}{self.topic_id}/").status_code, status.HTTP_204_NO_CONTENT
        )

        self.assertFalse(Thread.objects.exists())
        self.assertFalse(Post.objects.exists())

    def test_fehlerhafte_topics(self) -> None:
        taken: TestResponse = self.forum_admin.post(TOPICS_URL, {**TOPIC, "name": "Strategie"}, format="json")
        invalid: TestResponse = self.forum_admin.post(
            TOPICS_URL, {"name": " ", "description": "x" * 1025}, format="json"
        )

        self.assertEqual(taken.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(taken.json(), {"name": ["Ein Topic mit diesem Namen gibt es schon."]})
        self.assertEqual(invalid.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(set(invalid.json()), {"name", "description"})
        self.assertEqual(Topic.objects.count(), 1)

    def test_admin_schliesst_und_oeffnet_fremde_threads(self) -> None:
        url: str = f"{ADMIN_URL}threads/{self.thread_id}/closed/"

        closed: TestResponse = self.forum_admin.put(url, {"closed": True}, format="json")

        self.assertEqual((closed.json()["is_closed"], closed.json()["is_author"]), (True, False))
        self.assertEqual(self.anna.put(self.thread_url, THREAD).status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(self.forum_admin.put(url, {}, format="json").status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(self.forum_admin.put(url, {"closed": False}, format="json").json()["is_closed"])
        self.assertEqual(self.anna.put(self.thread_url, THREAD).status_code, status.HTTP_200_OK)

    def test_im_geschlossenen_thread_loescht_nur_der_admin(self) -> None:
        self.forum_admin.put(f"{ADMIN_URL}threads/{self.thread_id}/closed/", {"closed": True}, format="json")

        url: str
        for url in (f"/api/forum/posts/{self.post_id}/", self.thread_url):
            response: TestResponse = self.anna.delete(url)
            self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
            self.assertEqual(response.json(), {"detail": "Der Thread ist geschlossen."})

        self.assertEqual(
            self.forum_admin.delete(f"{ADMIN_URL}posts/{self.post_id}/").status_code, status.HTTP_204_NO_CONTENT
        )
        self.assertFalse(Post.objects.exists())

    def test_admin_verschiebt_fremde_threads(self) -> None:
        url: str = f"{ADMIN_URL}threads/{self.thread_id}/topic/"
        target_id: int = self.forum_admin.post(TOPICS_URL, TOPIC, format="json").json()["id"]

        moved: TestResponse = self.forum_admin.put(url, {"topic_id": target_id}, format="json")
        unknown: TestResponse = self.forum_admin.put(url, {"topic_id": target_id + 1}, format="json")

        self.assertEqual((moved.status_code, moved.json()["topic_id"]), (status.HTTP_200_OK, target_id))
        self.assertEqual(self.anna.get(self.threads_url).json()["count"], 0)
        self.assertEqual(unknown.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(unknown.json(), {"detail": "Dieses Topic gibt es nicht."})
        self.assertEqual(self.forum_admin.put(url, {}, format="json").status_code, status.HTTP_400_BAD_REQUEST)

    def test_admin_loescht_fremde_beitraege(self) -> None:
        url: str
        for url in (f"{ADMIN_URL}posts/{self.post_id}/", f"{ADMIN_URL}threads/{self.thread_id}/"):
            with self.subTest(url=url):
                self.assertEqual(self.forum_admin.delete(url).status_code, status.HTTP_204_NO_CONTENT)
                self.assertEqual(self.forum_admin.delete(url).status_code, status.HTTP_404_NOT_FOUND)

        self.assertFalse(Thread.objects.exists())

    def test_ohne_admin_forum_kein_zugang(self) -> None:
        """Auch die Autorin selbst schliesst ihren Thread nicht, und "Radish-Admin" genuegt nicht."""
        requests: list[tuple[str, str, dict[str, object]]] = [
            ("post", TOPICS_URL, {**TOPIC}),
            ("put", f"{TOPICS_URL}{self.topic_id}/", {**TOPIC}),
            ("delete", f"{TOPICS_URL}{self.topic_id}/", {}),
            ("put", f"{ADMIN_URL}threads/{self.thread_id}/closed/", {"closed": True}),
            ("put", f"{ADMIN_URL}threads/{self.thread_id}/topic/", {"topic_id": self.topic_id}),
            ("delete", f"{ADMIN_URL}threads/{self.thread_id}/", {}),
            ("delete", f"{ADMIN_URL}posts/{self.post_id}/", {}),
        ]
        clients: list[tuple[APIClient, int]] = [
            (self.anna, status.HTTP_403_FORBIDDEN),
            (forum_client("radish-admin", ADMIN_TOKEN), status.HTTP_403_FORBIDDEN),
            (APIClient(), status.HTTP_401_UNAUTHORIZED),
        ]
        client: APIClient
        expected: int
        method: str
        url: str
        body: dict[str, object]
        for client, expected in clients:
            for method, url, body in requests:
                with self.subTest(method=method, url=url, expected=expected):
                    response: TestResponse = getattr(client, method)(url, body, format="json")
                    self.assertEqual(response.status_code, expected)

        self.assertEqual(Topic.objects.get().name, "Strategie")
        self.assertFalse(Thread.objects.get().is_closed)
        self.assertTrue(Post.objects.exists())
