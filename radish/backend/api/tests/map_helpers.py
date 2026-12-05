"""
Helfer fuer die Tests der Karten (api/domain/maps/, admin/maps/, client/maps/):
eine kleine Karte als Payload und die Form der Antworten. Die Tile-Typen kommen
aus create_test_catalog() (helpers.py).
"""

from typing import TypedDict

from api.domain.maps.document import MapContent
from api.domain.maps.saving import create_map
from api.models import GameMap


class VictoryTilePayload(TypedDict):
    x: int
    y: int


class MapPayload(TypedDict, total=False):
    """Eine Karte zum Speichern. total=False, weil Tests Schluessel weglassen oder einzeln ersetzen."""

    name: str
    rows: list[list[str]]
    heights: list[list[int]]
    victory_tiles: list[VictoryTilePayload]


class MapData(TypedDict):
    """Eine Karte, wie die API sie liefert (api/domain/maps/document.MapDocument)."""

    name: str
    width: int
    height: int
    rows: list[list[str]]
    heights: list[list[int]]
    victory_tiles: list[VictoryTilePayload]


def furt_payload(name: str = "Furt") -> MapPayload:
    """
    Drei Felder breit, zwei hoch: oben Wiese, Wald auf einem Huegel und eine
    Furt, unten eine Strasse als Siegfeld, Wiese und ein Feld ohne Gelaende.
    """
    return {
        "name": name,
        "rows": [["meadow", "forest", "water_shallow"], ["road", "meadow", "void"]],
        "heights": [[0, 2, 0], [1, 0, 0]],
        "victory_tiles": [{"x": 0, "y": 1}],
    }


def save_furt(name: str = "Furt") -> GameMap:
    """Die Karte aus furt_payload() direkt gespeichert, ohne die API."""
    payload: MapPayload = furt_payload(name)
    content: MapContent = {
        "name": payload["name"],
        "rows": payload["rows"],
        "heights": payload["heights"],
        "victory_tiles": [{"x": tile["x"], "y": tile["y"]} for tile in payload["victory_tiles"]],
    }
    return create_map(content)


# Was die API fuer furt_payload() liefert.
FURT_DOCUMENT: MapData = {
    "name": "Furt",
    "width": 3,
    "height": 2,
    "rows": [["meadow", "forest", "water_shallow"], ["road", "meadow", "void"]],
    "heights": [[0, 2, 0], [1, 0, 0]],
    "victory_tiles": [{"x": 0, "y": 1}],
}
