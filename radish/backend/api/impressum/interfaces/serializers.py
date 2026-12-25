from rest_framework import serializers

from api.impressum.models import Impressum


class ImpressumSerializer(serializers.ModelSerializer):
    """Eingabe fuer das Impressum; jeder Wert darf leer sein, Leerzeichen am Rand fallen weg."""

    class Meta:
        model = Impressum
        exclude = ["id"]
