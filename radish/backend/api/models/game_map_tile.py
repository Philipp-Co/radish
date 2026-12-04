from django.core.validators import MaxValueValidator
from django.db import models

from api.models.game_map import GameMap
from api.models.limits import MAP_HEIGHT_MAX, MAP_WIDTH_MAX, MAP_Z_MAX
from api.models.terrain_type import TerrainType


class GameMapTile(models.Model):
    """
    Ein Feld einer Karte (GameMap) an (x, y), in Weltkoordinaten wie im Spiel:
    x die Stelle in der Zeile, y die Zeile von oben. Dazu sein Tile-Typ
    (TerrainType -- was der Typ im Spiel bedeutet, pflegt der Admin dort), seine
    Hoehe z und ob es ein Siegfeld ist.

    PROTECT auf den Typ: ein Typ, auf dem eine Karte steht, laesst sich nicht
    loeschen (TerrainType laesst sich ohnehin nicht loeschen, das Spiel braucht
    jeden). Was zusammenpassen muss -- jedes Feld genau einmal, auf "void" Hoehe
    0, Siegfelder nur auf Land --, prueft api/domain/maps/rules.py.
    """

    game_map = models.ForeignKey(GameMap, on_delete=models.CASCADE, related_name="tiles")
    x = models.PositiveSmallIntegerField(validators=[MaxValueValidator(MAP_WIDTH_MAX - 1)])
    y = models.PositiveSmallIntegerField(validators=[MaxValueValidator(MAP_HEIGHT_MAX - 1)])
    terrain = models.ForeignKey(TerrainType, on_delete=models.PROTECT, related_name="map_tiles")
    z = models.PositiveSmallIntegerField(default=0, validators=[MaxValueValidator(MAP_Z_MAX)])
    is_victory = models.BooleanField(default=False)

    class Meta:
        ordering = ["game_map", "y", "x"]
        constraints = [
            models.UniqueConstraint(fields=["game_map", "x", "y"], name="unique_tile_per_map_field"),
        ]

    def __str__(self) -> str:
        return f"{self.game_map.name} ({self.x}, {self.y})"
