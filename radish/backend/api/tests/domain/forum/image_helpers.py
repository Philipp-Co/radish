from io import BytesIO

from PIL import Image


def saved(image: Image.Image, image_format: str = "PNG", **options: object) -> bytes:
    """Speichert ein Bild in den Speicher.

    Args:
        image: Das Bild.
        image_format: Das Format, wie Pillow es nennt.
        options: Was Image.save sonst noch nimmt.

    Returns:
        Die Bytes der Datei.
    """
    output: BytesIO = BytesIO()
    image.save(output, image_format, **options)
    return output.getvalue()
