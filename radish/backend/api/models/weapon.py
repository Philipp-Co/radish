# Katalogeintraege einer Spezies sind gleich aufgebaut (Meta, Constraint);
# eine gemeinsame Basis braeuchte eine Migration.
# pylint: disable=duplicate-code

from django.db import models

from api.models.limits import MAX_NAME_BYTES, MaxUtf8BytesValidator
from api.models.profile_restricted import ProfileRestricted
from api.models.species import Species
from api.models.weapon_class import WeaponClass


class Weapon(ProfileRestricted):
    """
    Eine Waffe im Katalog einer Spezies. Alle Klassen (siehe WeaponClass)
    haben dieselben Werte und unterscheiden sich nur darin, wer sie traegt
    -- deshalb ein Modell mit weapon_class statt eines je Klasse.

    Wer sie tragen darf, legen unit_types/profiles fest (ProfileRestricted);
    anders als Ausruestung darf eine Entitaet dieselbe Waffe mehrfach fuehren.
    """

    species = models.ForeignKey(
        Species, on_delete=models.PROTECT, related_name="weapons"
    )
    # Geht ins Spiel; Grenze in Bytes, siehe limits.py.
    name = models.CharField(
        max_length=MAX_NAME_BYTES, validators=[MaxUtf8BytesValidator(MAX_NAME_BYTES)]
    )
    weapon_class = models.CharField(
        max_length=20, choices=WeaponClass.choices, default=WeaponClass.STANDARD
    )
    shots = models.PositiveSmallIntegerField()
    strength = models.PositiveSmallIntegerField()
    # Reichweite als Spanne: unterhalb von min_range kann die Waffe nicht
    # feuern (0 = keine Mindestreichweite).
    min_range = models.PositiveSmallIntegerField(default=0)
    max_range = models.PositiveSmallIntegerField()
    armor_penetration = models.PositiveSmallIntegerField()
    # Feuert im Spiel nur, wenn ihre Einheit vorbereitet ist (einen ganzen
    # eigenen Zug stillgestanden hat); sonst schweigt sie. db_default, damit
    # seed.sql ohne die Spalte weiter laedt.
    requires_preparation = models.BooleanField(default=False, db_default=False)
    # Feuert im Spiel ohne eigene Sichtlinie auf ein Feld, das eine andere
    # Einheit desselben Spielers sieht (Beobachter); Gelaende und Einheiten
    # dazwischen halten sie nicht auf. db_default, damit seed.sql ohne die
    # Spalte weiter laedt.
    indirect_fire = models.BooleanField(default=False, db_default=False)
    cost = models.PositiveIntegerField()

    class Meta(ProfileRestricted.Meta):
        ordering = ["species", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["species", "name"], name="unique_weapon_per_species"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.species})"
