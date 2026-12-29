from django.core.files.uploadedfile import UploadedFile
from rest_framework import serializers

from api.models.fraktionen.article import BANNER_BYTES_MAX


class ArticleImageSerializer(serializers.Serializer):
    """
    Eingabe fuer das Bild eines Artikels (multipart: "file"); validated_data["file"] sind seine
    Bytes. Prueft nur die hoechste Grenze, die des Banners; die Grenze der Art und ob es eine
    PNG ist, prueft die domain. Dateiname und Content-Type zaehlen nicht.
    """

    file = serializers.FileField()

    def validate_file(self, upload: UploadedFile) -> bytes:
        """Liest die Datei, wenn sie nicht zu gross ist.

        Args:
            upload: Die hochgeladene Datei, nicht leer.

        Returns:
            Ihre Bytes.

        Raises:
            ValidationError: Sie hat mehr als BANNER_BYTES_MAX Byte.
        """
        if (upload.size or 0) > BANNER_BYTES_MAX:
            raise serializers.ValidationError(f"Höchstens {BANNER_BYTES_MAX // (1024 * 1024)} MB je Bild.")
        return upload.read()
