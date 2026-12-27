from unittest import mock
from uuid import uuid4

from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from rest_framework import status
from rest_framework.test import APIClient

from api.domain.forum import threads
from api.domain.forum.images import clean_png
from api.tests.domain.forum.image_helpers import saved
from api.tests.helpers import TestResponse
from api.tests.interfaces.forum.forum_test_case import ForumTestCase

NOW: str = "api.interfaces.forum.throttles.UserRateThrottle.timer"


class AttachmentApiTests(ForumTestCase):
    """Bilder haengt der Autor einzeln an seinen Post, sehen kann sie jeder im Forum."""

    def setUp(self) -> None:
        super().setUp()
        # Die Zaehler der Ratenbegrenzung liegen im Cache und ueberleben sonst den Test.
        cache.clear()
        self.png: bytes = saved(Image.new("RGB", (2, 2), (10, 20, 30)), dpi=(72, 72))
        self.thread_url: str = self.create_thread(self.anna)
        self.posts_url: str = f"{self.thread_url}posts/"
        post: TestResponse = self.bert.post(self.posts_url, {"content": "Ja."}, format="json")
        self.upload_url: str = f"/api/forum/posts/{post.json()['id']}/attachments/"

    def _upload(self, data: bytes | None = None, client: APIClient | None = None) -> TestResponse:
        # Name und Content-Type luegen: beides zaehlt nicht.
        file: SimpleUploadedFile = SimpleUploadedFile("../boese.html", data or self.png, content_type="text/html")
        return (client or self.bert).post(self.upload_url, {"file": file}, format="multipart")

    def _uploaded_url(self) -> str:
        response: TestResponse = self._upload()
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertEqual(set(response.json()), {"id"})
        return f"/api/forum/attachments/{response.json()['id']}/"

    def test_post_nennt_die_id_und_jeder_im_forum_laedt_das_bild(self) -> None:
        url: str = self._uploaded_url()
        attachment_id: str = self.anna.get(self.posts_url).json()["posts"][0]["attachments"][0]

        self.assertEqual(url, f"/api/forum/attachments/{attachment_id}/")
        client: APIClient
        for client in (self.anna, self.bert, self.forum_admin):
            image: TestResponse = client.get(url)
            self.assertEqual(image.status_code, status.HTTP_200_OK)
            self.assertEqual(image.content, clean_png(self.png))
        self.assertEqual(image["Content-Type"], "image/png")
        self.assertEqual(image["X-Content-Type-Options"], "nosniff")
        self.assertEqual(image["Content-Disposition"], f'inline; filename="{attachment_id}.png"')
        self.assertEqual(image["Cache-Control"], "private, no-cache")

    def test_ohne_anmeldung_kein_bild(self) -> None:
        self.assertEqual(APIClient().get(self._uploaded_url()).status_code, status.HTTP_401_UNAUTHORIZED)

    def test_ein_bekanntes_bild_wird_nicht_noch_einmal_uebertragen(self) -> None:
        url: str = self._uploaded_url()
        etag: str = self.anna.get(url)["ETag"]

        with mock.patch("api.domain.forum.attachments.attachment_image") as loaded:
            again: TestResponse = self.anna.get(url, HTTP_IF_NONE_MATCH=etag)

        self.assertEqual((again.status_code, again.content), (status.HTTP_304_NOT_MODIFIED, b""))
        loaded.assert_not_called()
        self.bert.delete(url)
        self.assertEqual(self.anna.get(url, HTTP_IF_NONE_MATCH=etag).status_code, status.HTTP_404_NOT_FOUND)

    def test_nur_der_autor_haengt_an_und_entfernt(self) -> None:
        url: str = self._uploaded_url()

        self.assertEqual(self._upload(client=self.anna).status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.forum_admin.delete(url).status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.bert.delete(url).status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(self.anna.get(url).status_code, status.HTTP_404_NOT_FOUND)

    def test_zu_gross_kaputt_oder_ohne_datei(self) -> None:
        with mock.patch("api.interfaces.forum.serializers.attachment_serializer.ATTACHMENT_BYTES_MAX", 1024 * 1024):
            too_big: TestResponse = self._upload(b"x" * (1024 * 1024 + 1))
        self.assertEqual(too_big.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(too_big.json(), {"file": ["Höchstens 1 MB je Bild."]})
        self.assertEqual(self._upload(b"GIF89a").json(), {"file": ["Keine lesbare PNG-Datei."]})
        missing: TestResponse = self.bert.post(self.upload_url, {}, format="multipart")
        self.assertEqual((missing.status_code, set(missing.json())), (status.HTTP_400_BAD_REQUEST, {"file"}))

    def test_sechstes_bild_geschlossener_thread_und_unbekanntes(self) -> None:
        for _ in range(5):
            self._uploaded_url()
        self.assertEqual(self._upload().json(), {"detail": "Ein Post hat höchstens 5 Anhänge."})

        threads.set_thread_closed(self.anna.get(self.thread_url).json()["id"], 0, True)
        self.assertEqual(self._upload().status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(self.anna.get(f"/api/forum/attachments/{uuid4()}/").status_code, status.HTTP_404_NOT_FOUND)

    def test_hoechstens_zehn_uploads_je_minute_und_benutzer(self) -> None:
        with mock.patch(NOW, return_value=1000.0):
            for _ in range(10):
                self.assertEqual(self._upload(b"GIF89a").status_code, status.HTTP_400_BAD_REQUEST)
            blocked: TestResponse = self._upload()

            self.assertEqual(blocked.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
            self.assertEqual(
                blocked.json(), {"detail": "Zu viele Bilder hochgeladen. Bitte in 1 Min. noch einmal versuchen."}
            )
            self.assertEqual(blocked["Retry-After"], "60")
            # Ein anderer Benutzer hat seine eigene Zaehlung.
            self.assertEqual(self._upload(client=self.anna).status_code, status.HTTP_403_FORBIDDEN)
        with mock.patch(NOW, return_value=1061.0):
            self.assertEqual(self._upload().status_code, status.HTTP_201_CREATED)

    def test_hoechstens_hundert_uploads_am_tag(self) -> None:
        minute: int
        for minute in range(10):
            with mock.patch(NOW, return_value=1000.0 + 61 * minute):
                for _ in range(10):
                    self.assertEqual(self._upload(b"GIF89a").status_code, status.HTTP_400_BAD_REQUEST)

        with mock.patch(NOW, return_value=1000.0 + 61 * 10):
            blocked: TestResponse = self._upload()

        self.assertEqual(blocked.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        self.assertEqual(int(blocked["Retry-After"]), 86400 - 610)
