from django.test import TestCase

from api.domain.errors import Conflict, Forbidden, NotFound
from api.domain.forum import posts, threads, topics
from api.domain.forum.authors import AuthorIdentity
from api.domain.forum.posts import PostDocument
from api.models.forum import Author, Post

ANNA: AuthorIdentity = AuthorIdentity(7, "anna")
BERT: AuthorIdentity = AuthorIdentity(8, "bert")


class PostTests(TestCase):
    """Die Ablaeufe der Posts: Auflisten, Schreiben, Aendern, Loeschen."""

    def setUp(self) -> None:
        topic_id: int = topics.create_topic("Strategie", "Wie man gewinnt.")["id"]
        self.thread_id: int = threads.create_thread(topic_id, ANNA, "T", "D", "C")["id"]

    def _create(self, content: str = "Ja.", identity: AuthorIdentity = BERT) -> PostDocument:
        return posts.create_post(self.thread_id, identity, content)

    def _contents(self, number: str | None = None) -> list[str]:
        return [post["content"] for post in posts.posts_page(self.thread_id, ANNA.id, number)["posts"]]

    def test_jeder_schreibt_unter_einen_thread_der_aelteste_post_zuerst(self) -> None:
        first: PostDocument = self._create("Ja.", BERT)
        second: PostDocument = self._create("Nein.", ANNA)

        self.assertEqual(
            first,
            {
                "id": first["id"],
                "content": "Ja.",
                "author_name": "bert",
                "is_author": True,
                "created_at": first["created_at"],
                "updated_at": None,
                "attachments": [],
            },
        )
        self.assertEqual(
            posts.posts_page(self.thread_id, ANNA.id, None),
            {"posts": [{**first, "is_author": False}, second], "count": 2, "page": 1, "page_size": 20},
        )

    def test_eine_seite_hat_hoechstens_20_posts(self) -> None:
        contents: list[str] = [self._create(str(number))["content"] for number in range(21)]

        self.assertEqual(self._contents(), contents[:20])
        self.assertEqual(self._contents("2"), contents[20:])

    def test_autor_aendert_seinen_post(self) -> None:
        post: PostDocument = self._create()

        changed: PostDocument = posts.update_own_post(post["id"], BERT.id, "Doch.")

        self.assertIsNotNone(changed["updated_at"])
        self.assertEqual(changed, {**post, "content": "Doch.", "updated_at": changed["updated_at"]})
        self.assertEqual(self._contents(), ["Doch."])

    def test_fremde_posts_loescht_nur_ein_admin(self) -> None:
        post: PostDocument = self._create()

        with self.assertRaises(Forbidden):
            posts.update_own_post(post["id"], ANNA.id, "Doch.")
        with self.assertRaises(Forbidden):
            posts.delete_own_post(post["id"], ANNA.id)
        self.assertEqual(self._contents(), ["Ja."])

        posts.delete_post(post["id"])
        self.assertEqual(self._contents(), [])

    def test_im_geschlossenen_thread_loescht_nur_noch_ein_admin(self) -> None:
        post: PostDocument = self._create()
        self._create("Bleibt.")
        threads.set_thread_closed(self.thread_id, ANNA.id, True)

        with self.assertRaises(Conflict):
            self._create("Zu spaet.")
        with self.assertRaises(Conflict):
            posts.update_own_post(post["id"], BERT.id, "Zu spaet.")
        with self.assertRaises(Conflict):
            posts.delete_own_post(post["id"], BERT.id)
        self.assertEqual(self._contents(), ["Ja.", "Bleibt."])

        posts.delete_post(post["id"])
        self.assertEqual(self._contents(), ["Bleibt."])

    def test_unbekanntes_ist_nicht_gefunden(self) -> None:
        with self.assertRaises(NotFound):
            posts.posts_page(self.thread_id + 1, ANNA.id, None)
        with self.assertRaises(NotFound):
            posts.create_post(self.thread_id + 1, BERT, "Ja.")
        with self.assertRaises(NotFound):
            posts.update_own_post(1, BERT.id, "Ja.")
        with self.assertRaises(NotFound):
            posts.delete_own_post(1, BERT.id)
        with self.assertRaises(NotFound):
            posts.delete_post(1)

        self.assertFalse(Post.objects.exists())
        # Der gescheiterte Versuch hinterlaesst auch keinen Autor.
        self.assertFalse(Author.objects.filter(id=BERT.id).exists())
