from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models

from api.models.limits import MAP_HEIGHT_MAX, MAP_NAME_MAX_LENGTH, MAP_WIDTH_MAX


class GameMap(models.Model):
    """
    Eine Karte, auf der gespielt werden kann: ihr Gelaende Feld fuer Feld
    (GameMapTile), mit Hoehe und Siegfeldern -- was im Spiel eine Weltdefinition
    ist (radish/game/schema/world.schema.json). Wo Figuren stehen, gehoert wie
    dort nicht dazu.

    Angesprochen wird sie ueber ihren Namen (bis MAP_NAME_MAX_LENGTH Zeichen),
    der deshalb eindeutig ist und in einer URL stehen kann (kein "/"). Ins Spiel
    geht er nicht, siehe limits.py. Breite und Hoehe stehen mit hier, damit
    sich pruefen laesst, dass zu jedem Feld genau eine Kachel gehoert -- das
    stellt api/domain/maps/ beim Speichern sicher.
    """

    name = models.CharField(
        max_length=MAP_NAME_MAX_LENGTH,
        unique=True,
        validators=[RegexValidator(r"/", inverse_match=True, message="Der Name darf kein „/“ enthalten.")],
        error_messages={"unique": "Eine Karte mit diesem Namen gibt es schon."},
    )
    width = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(MAP_WIDTH_MAX)])
    height = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(MAP_HEIGHT_MAX)])

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name
