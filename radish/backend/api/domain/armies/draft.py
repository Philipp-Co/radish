"""
Eine Armee, wie die Schnittstelle sie einliest (ArmyWriteSerializer): Namen,
Spezies und Einheiten, die ids schon zu Katalog-Models aufgeloest. Die Regeln
dafuer stehen in rules.py, das Speichern in saving.py.
"""

from collections.abc import Callable
from typing import Literal, TypedDict

from api.models import EntityProfile, Equipment, Species, UnitType, Weapon, WeaponClass

# Die Waffenfelder einer Entitaet (siehe EntityDraft) --
# als Literal, damit sie den TypedDict typsicher indizieren.
WeaponKey = Literal["weapons", "heavy_weapons", "super_heavy_weapons"]


class EntityDraft(TypedDict):
    """Eine Entitaet, wie die Schnittstelle sie einliest: die ids sind schon zu Models aufgeloest."""

    profile: EntityProfile
    weapons: list[Weapon]
    heavy_weapons: list[Weapon]
    super_heavy_weapons: list[Weapon]
    equipment: list[Equipment]


class UnitDraft(TypedDict):
    """Eine Einheit der Armee."""

    unit_type: UnitType
    entities: list[EntityDraft]


class ArmyDraft(TypedDict):
    """Der vollstaendige Stand einer Armee, wie der Editor ihn schickt."""

    name: str
    species: Species
    units: list[UnitDraft]


# Waffenklassen einer Entitaet: Feld (ohne "_ids") -> (Klasse, Slots am
# Entitaetsprofil, Bezeichnung fuer Meldungen). Alle Waffen, auch schwere
# und super-schwere, traegt eine einzelne Entitaet.
ENTITY_WEAPON_CLASSES: dict[WeaponKey, tuple[WeaponClass, Callable[[EntityProfile], int], str]] = {
    "weapons": (WeaponClass.STANDARD, lambda profile: profile.weapon_slots, "Waffe"),
    "heavy_weapons": (WeaponClass.HEAVY, lambda profile: profile.heavy_weapon_slots, "schwere Waffe"),
    "super_heavy_weapons": (
        WeaponClass.SUPER_HEAVY,
        lambda profile: profile.super_heavy_weapon_slots,
        "super-schwere Waffe",
    ),
}
