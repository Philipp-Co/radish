from rest_framework import serializers

from api.models.datenschutz import Datenschutz


class DatenschutzSerializer(serializers.ModelSerializer):
    """Eingabe fuer die Datenschutzseite; jeder Wert darf leer sein, Leerzeichen am Rand fallen weg."""

    class Meta:
        model = Datenschutz
        exclude = ["id"]
