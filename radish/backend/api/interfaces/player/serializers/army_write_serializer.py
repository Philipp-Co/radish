from typing import Any, cast

from rest_framework import serializers

from api.domain.armies.draft import ArmyDraft
from api.domain.armies.rules import check_army, check_name_free
from api.domain.armies.saving import create_army, replace_army
from api.domain.errors import Invalid
from api.interfaces.player.serializers.unit_write_serializer import UnitWriteSerializer
from api.models import Army, Species


class ArmyWriteSerializer(serializers.Serializer):
    """
    Eingabe fuer das Anlegen (POST) und Speichern (PUT) einer Armee. Der
    Editor schickt immer den vollstaendigen Stand -- beim Speichern werden
    die Einheiten deshalb ersetzt statt einzeln abgeglichen.

    Erwartet im Kontext "player" (Besitzer der Armee) -- fuer die
    Eindeutigkeit des Namens, die nur je Spieler gilt.

    Die Regeln des Katalogs prueft api/domain/armies/rules.py, das Speichern
    uebernimmt api/domain/armies/saving.py; hier wird nur eingelesen.
    """

    name = serializers.CharField(max_length=255)
    species_id = serializers.PrimaryKeyRelatedField(
        queryset=Species.objects.all(), source="species"
    )
    units = UnitWriteSerializer(many=True, required=False, default=list)

    def validate_name(self, value: str) -> str:
        try:
            check_name_free(self.context["player"], value, self.instance)
        except Invalid as exc:
            raise serializers.ValidationError(exc.message) from exc
        return value

    # Any: Signatur von DRF Serializer.validate (Stubs); enger waere eine
    # Liskov-Verletzung.
    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        # Die Feld-Serializer haben attrs zu genau dieser Struktur aufgeloest
        # (PrimaryKeyRelatedField -> Model, verschachtelte Serializer).
        try:
            check_army(cast(ArmyDraft, attrs))
        except Invalid as exc:
            raise serializers.ValidationError(exc.message) from exc
        return attrs

    # Any: Signatur von DRF Serializer.create (Stubs); enger waere eine
    # Liskov-Verletzung.
    def create(self, validated_data: dict[str, Any]) -> Army:
        # Durch validate() bzw. die Feld-Serializer garantierte Struktur.
        return create_army(self.context["player"], cast(ArmyDraft, validated_data))

    # Any: Signatur von DRF Serializer.update (Stubs); enger waere eine
    # Liskov-Verletzung.
    def update(self, instance: Army, validated_data: dict[str, Any]) -> Army:
        # Durch validate() bzw. die Feld-Serializer garantierte Struktur.
        return replace_army(instance, cast(ArmyDraft, validated_data))
