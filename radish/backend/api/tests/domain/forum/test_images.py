import struct
import zlib
from io import BytesIO
from threading import Semaphore
from unittest import mock

from django.test import SimpleTestCase
from PIL import Image
from PIL.PngImagePlugin import PngInfo

from api.domain.errors import Busy, Invalid
from api.domain.forum.images import clean_png
from api.models.forum.attachment import ATTACHMENT_PIXELS_MAX
from api.tests.domain.forum.image_helpers import saved

SECRET: bytes = b"geheime-notiz"


def with_size(png: bytes, width: int, height: int) -> bytes:
    """Traegt in den Kopf einer PNG eine andere Groesse ein, mit passender Pruefsumme.

    Args:
        png: Eine heile PNG.
        width: Die behauptete Breite.
        height: Die behauptete Hoehe.

    Returns:
        Die PNG, deren Pixel nicht mehr zum Kopf passen.
    """
    header: bytes = b"IHDR" + struct.pack(">II", width, height) + png[24:29]
    return png[:12] + header + struct.pack(">I", zlib.crc32(header)) + png[33:]


class CleanPngTests(SimpleTestCase):
    """Aus einem Upload bleiben nur Pixel und Transparenz, und nur aus einer heilen PNG in den Grenzen."""

    def setUp(self) -> None:
        self.image: Image.Image = Image.new("RGBA", (3, 2), (10, 20, 30, 128))
        self.png: bytes = saved(self.image)

    def assert_rejected(self, data: bytes, message: str) -> None:
        """Prueft, dass clean_png die Daten mit dieser Meldung am Feld "file" ablehnt."""
        with self.assertRaises(Invalid) as raised:
            clean_png(data)
        self.assertEqual((raised.exception.message, raised.exception.field), (message, "file"))

    def test_metadaten_und_angehaengtes_verschwinden(self) -> None:
        text: PngInfo = PngInfo()
        text.add_text("Comment", SECRET.decode())
        exif: Image.Exif = Image.Exif()
        exif[0x010E] = SECRET.decode()
        data: bytes = saved(self.image, pnginfo=text, exif=exif, icc_profile=SECRET, dpi=(72, 72)) + SECRET
        self.assertIn(SECRET, data)

        cleaned: bytes = clean_png(data)

        # Gleich der PNG, die nie Metadaten hatte.
        self.assertEqual(cleaned, clean_png(self.png))
        self.assertEqual(Image.open(BytesIO(cleaned)).info, {})

    def test_pixel_und_transparenz_bleiben(self) -> None:
        palette: Image.Image = Image.new("P", (3, 2), 1)
        palette.putpalette([0, 0, 0, 10, 20, 30])
        data: bytes
        for data in (self.png, saved(palette, transparency=1), saved(Image.new("L", (3, 2), 7))):
            with self.subTest(mode=Image.open(BytesIO(data)).mode):
                before: Image.Image = Image.open(BytesIO(data)).convert("RGBA")
                after: Image.Image = Image.open(BytesIO(clean_png(data))).convert("RGBA")
                self.assertEqual((after.size, after.tobytes()), (before.size, before.tobytes()))

    def test_von_einer_animation_bleibt_das_erste_bild(self) -> None:
        second: Image.Image = Image.new("RGBA", (3, 2), (200, 0, 0, 255))
        data: bytes = saved(self.image, save_all=True, append_images=[second])
        self.assertIn(b"acTL", data)

        self.assertEqual(clean_png(data), clean_png(self.png))

    def test_nur_heile_png(self) -> None:
        photo: bytes = saved(self.image.convert("RGB"), "JPEG")
        palette: bytes = saved(Image.new("P", (3, 2)))
        without_palette: bytes = palette.replace(b"PLTE", b"puTt")
        data: bytes
        for data in (b"", b"kein Bild", photo, self.png[:8] + SECRET, self.png[:50], without_palette):
            with self.subTest(data=data[:12]):
                self.assert_rejected(data, "Keine lesbare PNG-Datei.")

    def test_zu_viele_pixel_fallen_vor_dem_dekodieren_auf(self) -> None:
        message: str = "Höchstens 4096 × 4096 Pixel."
        size: tuple[int, int]
        for size in ((ATTACHMENT_PIXELS_MAX + 1, 1), (1, ATTACHMENT_PIXELS_MAX + 1), (100_000, 100_000)):
            with self.subTest(size=size), mock.patch("PIL.ImageFile.ImageFile.load") as load:
                self.assert_rejected(with_size(self.png, *size), message)
                load.assert_not_called()

        widest: bytes = saved(Image.new("L", (ATTACHMENT_PIXELS_MAX, 1)))
        self.assertEqual(Image.open(BytesIO(clean_png(widest))).size, (ATTACHMENT_PIXELS_MAX, 1))

    def test_zu_grosses_ergebnis(self) -> None:
        with mock.patch("api.domain.forum.images.ENCODED_BYTES_MAX", 10):
            self.assert_rejected(self.png, "Das Bild ist zu groß. Bitte verkleinern.")

    def test_ohne_freien_platz_wird_abgelehnt(self) -> None:
        taken: Semaphore = Semaphore(0)
        with (
            mock.patch("api.domain.forum.images._slots", taken),
            mock.patch("api.domain.forum.images.SLOT_WAIT_SECONDS", 0.01),
        ):
            with self.assertRaises(Busy):
                clean_png(self.png)
            taken.release()
            self.assertTrue(clean_png(self.png))
