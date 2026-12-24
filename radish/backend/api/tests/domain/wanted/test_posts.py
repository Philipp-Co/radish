from datetime import datetime

from django.test import TestCase

from api.domain.errors import NotFound
from api.domain.wanted import posts
from api.models.wanted import WantedPost


class WantedPostTests(TestCase):
    """Die Ablaeufe der Beitraege von "Radish sucht": Reihenfolge, Ersetzen, Loeschen."""

    def test_neuester_beitrag_steht_zuerst(self) -> None:
        first: WantedPost = posts.create_post("Grafiker", "Fuer Einheiten.")
        second: WantedPost = posts.create_post("Tester", "Fuer den Client.")

        self.assertEqual(posts.all_posts(), [second, first])

    def test_aendern_ersetzt_titel_und_text_aber_nicht_den_zeitpunkt(self) -> None:
        post: WantedPost = posts.create_post("Grafiker", "Fuer Einheiten.")
        created_at: datetime = post.created_at

        posts.update_post(post.id, "Musiker", "Fuer das Menue.\nGern auch zwei.")

        self.assertEqual(
            [posts.post_document(stored) for stored in posts.all_posts()],
            [{
                "id": post.id,
                "title": "Musiker",
                "text": "Fuer das Menue.\nGern auch zwei.",
                "created_at": created_at,
            }],
        )

    def test_loeschen_entfernt_nur_den_genannten_beitrag(self) -> None:
        kept: WantedPost = posts.create_post("Grafiker", "Fuer Einheiten.")
        deleted: WantedPost = posts.create_post("Tester", "Fuer den Client.")

        posts.delete_post(deleted.id)

        self.assertEqual(posts.all_posts(), [kept])

    def test_unbekannter_beitrag_ist_nicht_gefunden(self) -> None:
        with self.assertRaises(NotFound):
            posts.update_post(1, "Musiker", "Fuer das Menue.")
        with self.assertRaises(NotFound):
            posts.delete_post(1)

        self.assertEqual(posts.all_posts(), [])
