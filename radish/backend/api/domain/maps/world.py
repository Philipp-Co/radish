"""
Eine Karte (GameMap) als Weltdefinition fuer das Spiel: das Format von
radish/game/schema/world.schema.json, das auch "welt" im Spielstart hat
(spielstart.schema.json, siehe api/domain/servers/instance_client.py) -- das
Gelaende als ein Zeichen je Feld, die Hoehen als eine Ziffer je Feld, dazu die
Siegfelder. Ohne Namen: der einer Karte darf laenger sein, als die Weltdatei
erlaubt, und das Spiel braucht ihn nicht (api/models/limits.py).
"""

from typing import TypedDict

from api.domain.maps.document import MapDocument, VictoryTile, map_document
from api.models import GameMap, TerrainCode

# Version des Formats (world.schema.json, "version").
WORLD_DEFINITION_VERSION = 1

# Das Zeichen jedes Tile-Typs in einer Weltdefinition -- wie "terrainRow" in
# world.schema.json und "weltZeile" in spielstart.schema.json, gelesen von
# RAD_TileTypeFromTerrain in radish/game/src/serialization/world_definition.c.
# Ein neuer Tile-Typ braucht hier sein Zeichen.
TERRAIN_CHARACTERS: dict[str, str] = {
    TerrainCode.VOID: "_",
    TerrainCode.GROUND: ".",
    TerrainCode.WATER_SHALLOW: "~",
    TerrainCode.MUD: ",",
    TerrainCode.MEADOW: ":",
    TerrainCode.FOREST: "^",
    TerrainCode.WATER_DEEP: "=",
    TerrainCode.CITY: "H",
    TerrainCode.ROAD: "+",
    TerrainCode.FORTIFICATION: "*",
    TerrainCode.DRAGONS_TEETH: "#",
    TerrainCode.HIGH_GRASS: ";",
}


class WorldDocument(TypedDict):
    """$defs/welt in spielstart.schema.json."""

    version: int
    rows: list[str]
    heights: list[str]
    victory_tiles: list[VictoryTile]


def world_document(game_map: GameMap) -> WorldDocument:
    """Die Karte als Weltdefinition, Zeile fuer Zeile von oben, wie das Spiel sie liest."""
    document: MapDocument = map_document(game_map)
    return {
        "version": WORLD_DEFINITION_VERSION,
        "rows": ["".join(TERRAIN_CHARACTERS[code] for code in row) for row in document["rows"]],
        "heights": ["".join(str(z) for z in row) for row in document["heights"]],
        "victory_tiles": document["victory_tiles"],
    }
