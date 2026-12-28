# Admin- und Spieler-API geben bewusst dieselben Felder aus, duerfen sich
# aber unabhaengig aendern.
# pylint: disable=duplicate-code

from rest_framework import serializers

from api.interfaces.armies.serializers.catalog_admin_serializer import (
    _current_or_new,
    _RestrictedCatalogAdminSerializer,
    _value,
)
from api.models import Species, Weapon


class AdminWeaponSerializer(_RestrictedCatalogAdminSerializer):
    species_id = serializers.PrimaryKeyRelatedField(
        queryset=Species.objects.all(), source="species"
    )
    species_name = serializers.CharField(source="species.name", read_only=True)

    immutable_fields = ("species",)

    class Meta:
        model = Weapon
        fields = [
            "id",
            "species_id",
            "species_name",
            "name",
            "weapon_class",
            "shots",
            "strength",
            "min_range",
            "max_range",
            "armor_penetration",
            "requires_preparation",
            "indirect_fire",
            "cost",
            "unit_type_ids",
            "profile_ids",
            "in_use",
        ]

    # Die Stubs typisieren attrs als Any; es sind die validierten Daten, ein
    # dict von Feldname auf Wert.
    def validate(self, attrs: dict[str, object]) -> dict[str, object]:
        attrs = super().validate(attrs)
        # Bisheriger Stand bzw. eine neue Waffe mit den Defaults des Modells.
        entry: Weapon = _current_or_new(self.instance, Weapon)
        if _value(attrs, "min_range", lambda: entry.min_range, int) > _value(
            attrs, "max_range", lambda: entry.max_range, int
        ):
            raise serializers.ValidationError(
                {"min_range": "Darf nicht groesser als die Maximalreichweite sein."}
            )
        return attrs
