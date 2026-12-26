from rest_framework import status

from api.domain.forum import threads
from api.models.forum import Thread
from api.tests.helpers import TestResponse
from api.tests.interfaces.forum.forum_test_case import THREAD, ForumTestCase


class ThreadApiTests(ForumTestCase):
    """Threads schreibt jeder Benutzer des Forums; aendern und loeschen nur der Autor."""

    def test_angelegter_thread_steht_mit_namen_in_der_liste(self) -> None:
        url: str = self.create_thread(self.anna)

        own: dict[str, object] = self.anna.get(url).json()
        listed: dict[str, object] = self.bert.get(self.threads_url).json()

        self.assertEqual(
            set(own),
            {
                "id", "topic_id", "title", "description", "content", "author_name", "is_author", "is_closed",
                "created_at", "updated_at", "post_count",
            },
        )
        self.assertEqual((own["author_name"], own["is_author"], own["title"]), ("anna", True, THREAD["title"]))
        summary: dict[str, object] = {name: value for name, value in own.items() if name != "content"}
        self.assertEqual(
            listed, {"threads": [{**summary, "is_author": False}], "count": 1, "page": 1, "page_size": 20}
        )

    def test_neueste_threads_liefern_auch_den_inhalt(self) -> None:
        url: str = self.create_thread(self.anna)

        newest: dict[str, object] = self.bert.get("/api/forum/threads/newest/").json()

        self.assertEqual(newest, {"threads": [self.bert.get(url).json()]})

    def test_geschlossene_threads_nur_auf_nachfrage(self) -> None:
        url: str = self.create_thread(self.anna)
        thread_id: int = self.anna.get(url).json()["id"]
        threads.set_thread_closed(thread_id, 0, True)

        self.assertEqual(self.anna.get(self.threads_url).json()["count"], 0)
        self.assertEqual(self.anna.get(self.threads_url, {"closed": "1"}).json()["threads"][0]["id"], thread_id)
        self.assertEqual(self.anna.put(url, THREAD, format="json").status_code, status.HTTP_409_CONFLICT)

    def test_nur_der_autor_aendert_und_loescht(self) -> None:
        url: str = self.create_thread(self.anna)
        changed: dict[str, str] = {**THREAD, "title": "Zweiter Zug"}

        self.assertEqual(self.bert.put(url, changed, format="json").status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.bert.delete(url).status_code, status.HTTP_403_FORBIDDEN)
        # Fremdes loescht ein Forum-Admin nur unter forum/admin/.
        self.assertEqual(self.forum_admin.delete(url).status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.anna.get(url).json()["title"], THREAD["title"])

        self.assertEqual(self.anna.put(url, changed, format="json").json()["title"], "Zweiter Zug")
        self.assertEqual(self.anna.delete(url).status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(self.anna.get(url).status_code, status.HTTP_404_NOT_FOUND)

    def test_leere_und_zu_lange_texte_sind_feldfehler(self) -> None:
        response: TestResponse = self.anna.post(
            self.threads_url, {"title": "x" * 129, "description": "x" * 513, "content": "  "}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(set(response.json()), {"title", "description", "content"})
        self.assertFalse(Thread.objects.exists())

    def test_autor_und_zustand_kommen_nicht_aus_der_anfrage(self) -> None:
        response: TestResponse = self.anna.post(
            self.threads_url, {**THREAD, "author": 1, "author_name": "bert", "is_closed": True}, format="json"
        )

        self.assertEqual((response.json()["author_name"], response.json()["is_closed"]), ("anna", False))
