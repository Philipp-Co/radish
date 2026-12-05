"""
Eine Karte anlegen oder ganz ersetzen -- jeweils in einer Transaktion, damit
sie nie halb gespeichert ist. Setzt gepruefte Daten voraus (rules.map_problems):
alle Zeilen gleich lang, jeder Code ein TerrainType.
"""

from django.db import transaction

from api.domain.maps.document import MapContent
from api.models import GameMap, GameMapTile, TerrainType


@transaction.atomic
def create_map(content: MapContent) -> GameMap:
    return _save(GameMap(), content)


@transaction.atomic
def replace_map(game_map: GameMap, content: MapContent) -> GameMap:
    """Name, Groesse und jedes Feld neu -- was "content" nicht nennt, gibt es danach nicht mehr."""
    game_map.tiles.all().delete()
    return _save(game_map, content)


def _save(game_map: GameMap, content: MapContent) -> GameMap:
    rows: list[list[str]] = content["rows"]
    heights: list[list[int]] = content["heights"]
    game_map.name = content["name"]
    game_map.height = len(rows)
    game_map.width = len(rows[0])
    game_map.save()

    terrain: dict[str, TerrainType] = {entry.code: entry for entry in TerrainType.objects.all()}
    victory: set[tuple[int, int]] = {(tile["x"], tile["y"]) for tile in content["victory_tiles"]}
    GameMapTile.objects.bulk_create(
        GameMapTile(game_map=game_map, x=x, y=y, terrain=terrain[code], z=heights[y][x], is_victory=(x, y) in victory)
        for y, row in enumerate(rows)
        for x, code in enumerate(row)
    )
    return game_map
