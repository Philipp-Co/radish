from unittest import mock
from uuid import UUID, uuid4

from django.test import TestCase
from PIL import Image

from api.domain.errors import Conflict, Forbidden, Invalid, NotFound
from api.domain.forum import attachments, posts, threads, topics
from api.domain.forum.authors import AuthorIdentity
from api.domain.forum.images import clean_png
from api.models.forum import Attachment
from api.tests.domain.forum.image_helpers import saved

CLEAN_PNG: str = "api.domain.forum.attachments.clean_png"

ANNA: AuthorIdentity = AuthorIdentity(7, "anna")
BERT: AuthorIdentity = AuthorIdentity(8, "bert")


class AttachmentTests(TestCase):
    """Bilder haengt nur der Autor an seinen Post, hoechstens fuenf, solange der Thread offen ist."""

    def setUp(self) -> None:
        topic_id: int = topics.create_topic("Strategie", "Wie man gewinnt.")["id"]
        self.thread_id: int = threads.create_thread(topic_id, ANNA, "T", "D", "C")["id"]
        self.post_id: int = posts.create_post(self.thread_id, BERT, "Ja.")["id"]
        self.png: bytes = saved(Image.new("L", (2, 2), 7), dpi=(72, 72))

    def _attach(self, author: AuthorIdentity = BERT) -> UUID:
        return attachments.add_own_attachment(self.post_id, author.id, self.png)["id"]

    def _listed(self) -> list[UUID]:
        return posts.posts_page(self.thread_id, ANNA.id, None)["posts"][0]["attachments"]

    def test_anhaenge_stehen_am_post_der_aelteste_zuerst(self) -> None:
        ids: list[UUID] = [self._attach(), self._attach()]

        self.assertEqual(self._listed(), ids)
        self.assertEqual(attachments.attachment_image(ids[0]), clean_png(self.png))
        self.assertNotEqual(clean_png(self.png), self.png)
        changed: posts.PostDocument = posts.update_own_post(self.post_id, BERT.id, "Doch.")
        self.assertEqual(changed["attachments"], ids)

    def test_anhaengen_zaehlt_nicht_als_aenderung_des_textes(self) -> None:
        self._attach()

        self.assertIsNone(posts.posts_page(self.thread_id, ANNA.id, None)["posts"][0]["updated_at"])

    def test_hoechstens_fuenf_je_post(self) -> None:
        ids: list[UUID] = [self._attach() for _ in range(5)]

        with self.assertRaisesMessage(Conflict, "Ein Post hat höchstens 5 Anhänge."):
            self._attach()

        attachments.delete_own_attachment(ids[0], BERT.id)
        ids.append(self._attach())
        self.assertEqual(self._listed(), ids[1:])

    def test_kaputtes_bild_wird_nicht_gespeichert(self) -> None:
        with self.assertRaises(Invalid):
            attachments.add_own_attachment(self.post_id, BERT.id, b"kein Bild")

        self.assertEqual(self._listed(), [])

    def test_nur_der_autor_und_nur_im_offenen_thread(self) -> None:
        attachment_id: UUID = self._attach()

        with self.assertRaises(Forbidden):
            self._attach(ANNA)
        with self.assertRaises(Forbidden):
            attachments.delete_own_attachment(attachment_id, ANNA.id)
        threads.set_thread_closed(self.thread_id, ANNA.id, True)
        with self.assertRaises(Conflict):
            self._attach()
        with self.assertRaises(Conflict):
            attachments.delete_own_attachment(attachment_id, BERT.id)

        self.assertEqual(self._listed(), [attachment_id])
        self.assertTrue(attachments.attachment_image(attachment_id))

    def test_wer_nicht_anhaengen_darf_loest_kein_neukodieren_aus(self) -> None:
        with mock.patch(CLEAN_PNG) as clean, self.assertRaises(Forbidden):
            self._attach(ANNA)

        clean.assert_not_called()

    def test_thread_schliesst_waehrend_des_neukodierens(self) -> None:
        def close_thread(data: bytes) -> bytes:
            threads.set_thread_closed(self.thread_id, ANNA.id, True)
            return data

        with mock.patch(CLEAN_PNG, side_effect=close_thread), self.assertRaises(Conflict):
            self._attach()

        self.assertEqual(self._listed(), [])

    def test_mit_dem_post_verschwinden_seine_anhaenge(self) -> None:
        self._attach()

        posts.delete_post(self.post_id)

        self.assertFalse(Attachment.objects.exists())

    def test_unbekanntes_ist_nicht_gefunden(self) -> None:
        attachments.check_attachment_exists(self._attach())
        with self.assertRaises(NotFound):
            attachments.add_own_attachment(self.post_id + 1, BERT.id, self.png)
        with self.assertRaises(NotFound):
            attachments.delete_own_attachment(uuid4(), BERT.id)
        with self.assertRaises(NotFound):
            attachments.attachment_image(uuid4())
        with self.assertRaises(NotFound):
            attachments.check_attachment_exists(uuid4())

    def test_eine_seite_laedt_die_ids_mit_einer_abfrage_und_keine_bilder(self) -> None:
        self._attach()
        posts.create_post(self.thread_id, ANNA, "Nein.")

        # Gibt es den Thread, wie viele Posts, die Posts, ihre Anhaenge.
        with self.assertNumQueries(4) as queries:
            self._listed()

        self.assertNotIn('"data"', " ".join(query["sql"] for query in queries.captured_queries))
