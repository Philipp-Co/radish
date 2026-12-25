from rest_framework import serializers

from api.models.lizenzen.license import LICENSE_URL_MAX_LENGTH, LICENSE_VALUE_MAX_LENGTH

# Eine Webadresse oder ein Pfad auf dem eigenen Server. Alles andere, etwa
# "javascript:" oder "//fremder-server", waere als Link auf der Seite gefaehrlich.
LICENSE_URL_PATTERN: str = r"^(https?://[^\s/\\]\S*|/(?![/\\])\S*)$"


class LicenseSerializer(serializers.Serializer):
    """Eingabe fuer eine Lizenz; alle Felder sind Pflicht, Leerzeichen am Rand fallen weg."""

    name = serializers.CharField(max_length=LICENSE_VALUE_MAX_LENGTH)
    usage = serializers.CharField(max_length=LICENSE_VALUE_MAX_LENGTH)
    license = serializers.CharField(max_length=LICENSE_VALUE_MAX_LENGTH, source="license_name")
    license_url = serializers.RegexField(
        LICENSE_URL_PATTERN,
        max_length=LICENSE_URL_MAX_LENGTH,
        error_messages={"invalid": "Bitte eine Adresse mit http:// oder https:// oder einen Pfad mit / angeben."},
    )
