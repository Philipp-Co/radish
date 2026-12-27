from rest_framework import serializers

from api.models.forum.numbered_entry import ENTRY_DESCRIPTION_MAX_LENGTH, ENTRY_NAME_MAX_LENGTH, ENTRY_NUMBER_MAX


class NumberedEntrySerializer(serializers.Serializer):
    """Eingabe fuer einen Listeneintrag; Leerzeichen am Rand fallen weg, nur Leerzeichen gilt als leer."""

    number = serializers.IntegerField(min_value=1, max_value=ENTRY_NUMBER_MAX)
    name = serializers.CharField(max_length=ENTRY_NAME_MAX_LENGTH)
    description = serializers.CharField(max_length=ENTRY_DESCRIPTION_MAX_LENGTH)
