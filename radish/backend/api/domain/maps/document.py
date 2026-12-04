"""
Eine Karte (GameMap) als Dokument der API -- im Aufbau wie eine Weltdefinition
des Spiels (radish/game/schema/world.schema.json), aber mit den Codes der
Tile-Typen (TerrainCode) statt ihrer Zeichen: "rows" das Gelaende Zeile fuer
Zeile von oben (y = 0), in der Zeile das Feld an Stelle x; "heights" die Hoehe
z jedes Feldes im selben Raster; "victory_tiles" die Siegfelder. Admin- und
Spieler-Endpunkte liefern es gleich aus.
"""

from typing import TypedDict

from django.db.models import QuerySet

from api.models import GameMap, GameMapTile, TerrainCode


class VictoryTile(TypedDict):
    x: int
    y: int


class MapContent(TypedDict):
    """Was eine Karte ausmacht, wie es zum Speichern hereinkommt (rules.py, saving.py)."""

    name: str
    rows: list[list[str]]
    heights: list[list[int]]
    victory_tiles: list[VictoryTile]


class MapDocument(MapContent):
    """Die Karte, wie die API sie liefert: dazu Breite und Hoehe."""

    width: int
    height: int


def map_names() -> list[str]:
    """Die Namen aller Karten, alphabetisch -- mehr braucht die Auswahl nicht, der Name ist eindeutig."""
    return list(GameMap.objects.order_by("name").values_list("name", flat=True))


def flat_heights(rows: list[list[str]]) -> list[list[int]]:
    """Die Hoehen einer Karte ohne eigene Angabe: alles auf z = 0, im Raster von "rows"."""
    return [[0] * len(row) for row in rows]


def map_document(game_map: GameMap) -> MapDocument:
    """
    Die Karte als Dokument. Ein Feld ohne Kachel -- was saving.py nicht
    zulaesst -- erschiene als "void" auf Hoehe 0.
    """
    rows: list[list[str]] = [[TerrainCode.VOID.value] * game_map.width for _ in range(game_map.height)]
    heights: list[list[int]] = flat_heights(rows)
    victory_tiles: list[VictoryTile] = []
    tiles: QuerySet[GameMapTile] = game_map.tiles.select_related("terrain").order_by("y", "x")
    tile: GameMapTile
    for tile in tiles:
        rows[tile.y][tile.x] = tile.terrain.code
        heights[tile.y][tile.x] = tile.z
        if tile.is_victory:
            victory_tiles.append({"x": tile.x, "y": tile.y})
    return {
        "name": game_map.name,
        "width": game_map.width,
        "height": game_map.height,
        "rows": rows,
        "heights": heights,
        "victory_tiles": victory_tiles,
    }
