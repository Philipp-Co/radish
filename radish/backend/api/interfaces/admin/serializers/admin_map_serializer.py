from typing import Any, cast

from rest_framework import serializers

from api.domain.maps.document import MapContent, VictoryTile, flat_heights
from api.domain.maps.rules import map_problems
from api.domain.maps.saving import create_map, replace_map
from api.models import MAP_HEIGHT_MAX, MAP_WIDTH_MAX, MAP_Z_MAX, GameMap, TerrainType


class _VictoryTileSerializer(serializers.Serializer):
    x = serializers.IntegerField(min_value=0, max_value=MAP_WIDTH_MAX - 1)
    y = serializers.IntegerField(min_value=0, max_value=MAP_HEIGHT_MAX - 1)


class AdminMapSerializer(serializers.ModelSerializer):
    """
    Eine Karte zum Anlegen oder ganz Ersetzen, im Format von
    api/domain/maps/document.py: "name", "rows" (Codes der Tile-Typen, Zeile
    fuer Zeile), wahlweise "heights" (fehlt: alles auf 0) und "victory_tiles"
    (fehlt: keine). Breite und Hoehe ergeben sich aus "rows". Ob alles
    zusammenpasst, prueft api/domain/maps/rules.py. Nur zum Schreiben -- die
    Antwort ist das Dokument aus api/domain/maps/document.map_document, nicht
    serializer.data.

    Der Name kommt mit seinen Regeln aus dem Model (eindeutig, hoechstens 128
    Zeichen, kein "/").
    """

    rows = serializers.ListField(
        child=serializers.ListField(child=serializers.CharField(max_length=20), min_length=1, max_length=MAP_WIDTH_MAX),
        min_length=1,
        max_length=MAP_HEIGHT_MAX,
    )
    heights = serializers.ListField(
        child=serializers.ListField(child=serializers.IntegerField(min_value=0, max_value=MAP_Z_MAX)),
        required=False,
    )
    victory_tiles = serializers.ListField(child=_VictoryTileSerializer(), required=False)

    class Meta:
        model = GameMap
        fields = ["name", "rows", "heights", "victory_tiles"]

    def validate(self, attrs: dict[str, object]) -> dict[str, object]:
        # cast: attrs ist fuer DRF nur dict[str, object]; die Typen garantieren
        # die Felder oben bzw. das Model ("name" ist Pflicht).
        rows: list[list[str]] = cast(list[list[str]], attrs["rows"])
        content: MapContent = {
            "name": cast(str, attrs["name"]),
            "rows": rows,
            "heights": cast(list[list[int]], attrs.get("heights", flat_heights(rows))),
            "victory_tiles": cast(list[VictoryTile], attrs.get("victory_tiles", [])),
        }
        problems: dict[str, list[str]] = map_problems(content, TerrainType.objects.values_list("code", flat=True))
        if problems:
            raise serializers.ValidationError(problems)
        # cast: ein TypedDict ist zur Laufzeit ein dict, fuer mypy aber keins.
        return cast(dict[str, object], content)

    # Any: Signatur von DRF Serializer.create (Stubs); enger waere eine
    # Liskov-Verletzung.
    def create(self, validated_data: dict[str, Any]) -> GameMap:
        # Durch validate() garantierte Struktur.
        return create_map(cast(MapContent, validated_data))

    # Any: Signatur von DRF Serializer.update (Stubs), siehe create.
    def update(self, instance: GameMap, validated_data: dict[str, Any]) -> GameMap:
        # Durch validate() garantierte Struktur.
        return replace_map(instance, cast(MapContent, validated_data))
