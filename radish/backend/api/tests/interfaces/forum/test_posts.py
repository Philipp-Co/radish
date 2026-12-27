from rest_framework import status

from api.domain.forum import threads
from api.tests.helpers import TestResponse
from api.tests.interfaces.forum.forum_test_case import ForumTestCase


class PostApiTests(ForumTestCase):
    """Posts schreibt jeder unter jeden offenen Thread; aendern und loeschen nur der Autor."""

    def setUp(self) -> None:
        super().setUp()
        self.thread_url: str = self.create_thread(self.anna)
        self.posts_url: str = f"{self.thread_url}posts/"

    def _create_post(self) -> str:
        response: TestResponse = self.bert.post(self.posts_url, {"content": "Ja."}, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        return f"/api/forum/posts/{response.json()['id']}/"

    def test_post_unter_einem_fremden_thread(self) -> None:
        self._create_post()

        page: dict[str, list[dict[str, object]]] = self.anna.get(self.posts_url).json()

        self.assertEqual(
            set(page["posts"][0]),
            {"id", "content", "author_name", "is_author", "created_at", "updated_at", "attachments"},
        )
        self.assertEqual((page["posts"][0]["author_name"], page["posts"][0]["is_author"]), ("bert", False))
        self.assertEqual((page["count"], page["page"], page["page_size"]), (1, 1, 20))
        self.assertEqual(self.anna.get(self.thread_url).json()["post_count"], 1)

    def test_nur_der_autor_aendert_und_loescht(self) -> None:
        url: str = self._create_post()

        self.assertEqual(self.anna.put(url, {"content": "Nein."}).status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.anna.delete(url).status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.bert.put(url, {"content": "Doch."}).json()["content"], "Doch.")
        self.assertEqual(self.bert.delete(url).status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(self.bert.get(self.posts_url).json()["posts"], [])

    def test_leer_zu_lang_oder_geschlossen(self) -> None:
        content: str
        for content in (" ", "x" * 4097):
            response: TestResponse = self.bert.post(self.posts_url, {"content": content}, format="json")
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
            self.assertEqual(set(response.json()), {"content"})
        threads.set_thread_closed(self.anna.get(self.thread_url).json()["id"], 0, True)

        response = self.bert.post(self.posts_url, {"content": "Zu spaet."}, format="json")

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(response.json(), {"detail": "Der Thread ist geschlossen."})
