"""
Ob eine Karte so gespeichert werden darf -- dieselben Regeln, mit denen das
Spiel eine Weltdefinition laedt (radish/game/src/serialization/
world_definition.c, radish/game/schema/world.schema.json), damit eine Karte aus
dem Katalog nicht erst beim Spielstart scheitert. Die Form der Daten (Listen,
Zahlen, die Grenzen jedes einzelnen Wertes) prueft vorher der Serializer;
hier geht es darum, was zusammenpassen muss.
"""

from collections.abc import Iterable, Sequence

from api.domain.maps.document import MapContent, VictoryTile
from api.models import TerrainCode

# Die Typen, auf denen ein Siegfeld liegen darf: Land, wie
# RAD_TileTypeHoldsVictory in world_definition.c -- nicht "void", keins der
# beiden Wasser und keine Drachenzaehne. Ein neuer Tile-Typ gehoert hier
# hinein, wenn das Spiel ihn dort aufnimmt.
VICTORY_TERRAIN: frozenset[str] = frozenset(
    {
        TerrainCode.GROUND,
        TerrainCode.MUD,
        TerrainCode.MEADOW,
        TerrainCode.FOREST,
        TerrainCode.CITY,
        TerrainCode.ROAD,
        TerrainCode.FORTIFICATION,
        TerrainCode.HIGH_GRASS,
    }
)


def map_problems(content: MapContent, known_codes: Iterable[str]) -> dict[str, list[str]]:
    """
    Was an der Karte nicht stimmt, nach Feld des Dokuments ("rows", "heights",
    "victory_tiles"); leer, wenn nichts. "known_codes" sind die Tile-Typen, die
    es gibt (TerrainType.code).
    """
    rows: list[list[str]] = content["rows"]
    if len({len(row) for row in rows}) > 1:
        return {"rows": ["Alle Zeilen muessen gleich lang sein."]}
    problems: dict[str, list[str]] = {
        "rows": _terrain_problems(rows, known_codes),
        "heights": _height_problems(rows, content["heights"]),
        "victory_tiles": _victory_problems(rows, content["victory_tiles"]),
    }
    return {field: messages for field, messages in problems.items() if messages}


def _terrain_problems(rows: list[list[str]], known_codes: Iterable[str]) -> list[str]:
    unknown: list[str] = sorted({code for row in rows for code in row} - set(known_codes))
    return [f"Unbekannter Tile-Typ „{code}“." for code in unknown]


def _height_problems(rows: list[list[str]], heights: list[list[int]]) -> list[str]:
    """Gleiches Raster wie "rows"; ein Feld ohne Gelaende hat keine Hoehe."""
    if _shape(heights) != _shape(rows):
        return ["Die Hoehen muessen dasselbe Raster haben wie die Zeilen."]
    return [
        f"Feld ({x}, {y}) hat kein Gelaende und deshalb keine Hoehe -- dort muss 0 stehen."
        for x, y in _raised_voids(rows, heights)
    ]


def _shape(grid: Sequence[Sequence[object]]) -> list[int]:
    """Die Laenge jeder Zeile eines Rasters."""
    return [len(row) for row in grid]


def _raised_voids(rows: list[list[str]], heights: list[list[int]]) -> list[tuple[int, int]]:
    """Die Felder (x, y) ohne Gelaende, die trotzdem eine Hoehe haben."""
    return [
        (x, y)
        for y, row in enumerate(rows)
        for x, code in enumerate(row)
        if code == TerrainCode.VOID and heights[y][x] != 0
    ]


def _victory_problems(rows: list[list[str]], victory_tiles: list[VictoryTile]) -> list[str]:
    problems: list[str] = []
    seen: set[tuple[int, int]] = set()
    tile: VictoryTile
    for tile in victory_tiles:
        problems += _victory_tile_problems(rows, tile, seen)
        seen.add((tile["x"], tile["y"]))
    return problems


def _victory_tile_problems(rows: list[list[str]], tile: VictoryTile, seen: set[tuple[int, int]]) -> list[str]:
    """Ein Siegfeld: in der Karte, nur einmal, auf Land."""
    x: int = tile["x"]
    y: int = tile["y"]
    label: str = f"Siegfeld ({x}, {y})"
    if y >= len(rows) or x >= len(rows[y]):
        return [f"{label} liegt ausserhalb der Karte."]
    if (x, y) in seen:
        return [f"{label} kommt mehrfach vor."]
    if rows[y][x] not in VICTORY_TERRAIN:
        return [f"{label} liegt auf „{_terrain_label(rows[y][x])}“ -- ein Siegfeld braucht Land."]
    return []


def _terrain_label(code: str) -> str:
    """Die Bezeichnung eines Typs fuer Meldungen; ein unbekannter (schon gemeldet) bleibt sein Code."""
    return TerrainCode(code).label if code in TerrainCode.values else code
