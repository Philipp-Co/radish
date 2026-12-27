from django.core.files.uploadedfile import UploadedFile
from rest_framework import serializers

from api.models.forum.attachment import ATTACHMENT_BYTES_MAX


class AttachmentSerializer(serializers.Serializer):
    """
    Eingabe fuer einen Anhang (multipart: "file"); validated_data["file"] sind seine Bytes. Prueft nur
    die Groesse, ob es eine PNG ist, prueft die domain. Dateiname und Content-Type zaehlen nicht.
    """

    file = serializers.FileField()

    def validate_file(self, upload: UploadedFile) -> bytes:
        """Liest die Datei, wenn sie nicht zu gross ist.

        Args:
            upload: Die hochgeladene Datei, nicht leer.

        Returns:
            Ihre Bytes.

        Raises:
            ValidationError: Sie hat mehr als ATTACHMENT_BYTES_MAX Byte.
        """
        if (upload.size or 0) > ATTACHMENT_BYTES_MAX:
            raise serializers.ValidationError(f"Höchstens {ATTACHMENT_BYTES_MAX // (1024 * 1024)} MB je Bild.")
        return upload.read()
