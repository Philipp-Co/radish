"""
Den Armeekatalog lesen: die Abfrage dazu und eine Spezies als Dokument, samt dem,
was jeder Einheitentyp tragen kann. Gepflegt wird der Katalog ueber interfaces/armies/.
"""

# Die Dokumente nennen dieselben Felder wie die Models und die Serializer des Katalogs
# -- gleiche Fachbegriffe, kein kopierter Code.
# pylint: disable=duplicate-code

from typing import TypedDict

from django.conf import settings
from django.db.models import QuerySet

from api.domain.armies.draft import ENTITY_WEAPON_CLASSES, WeaponKey
from api.domain.armies.rules import UNIT_WEAPON_LIMITS
from api.domain.caching import cached, invalidate
from api.domain.errors import NotFound
from api.models import EntityProfile, Equipment, Species, UnitType, Weapon

# Der Cache-Bereich der Namen und Kataloge aller Spezies.
CATALOG_AREA: str = "armies.catalog"

# Welche Slots und welche Hoechstzahl fuer eine Waffe gelten, haengt an ihrer Klasse.
_KEY_OF_WEAPON_CLASS: dict[str, WeaponKey] = {
    weapon_class: key for key, (weapon_class, _, _) in ENTITY_WEAPON_CLASSES.items()
}


class ProfileDocument(TypedDict):
    """Die Werte eines Profils."""

    id: int
    name: str
    health: int
    armor: int
    toughness: int
    strength: int
    accuracy: int
    equipment_slots: int
    weapon_slots: int
    heavy_weapon_slots: int
    super_heavy_weapon_slots: int
    cost: int
    min_count: int
    max_count: int


class UnitTypeDocument(TypedDict):
    """Ein Einheitentyp; weapon_ids und equipment_ids nennen, was mindestens eines seiner Profile tragen kann."""

    id: int
    name: str
    min_entities: int
    max_entities: int
    max_heavy_weapons: int | None
    max_super_heavy_weapons: int | None
    transport_capacity: int
    can_capture_objectives: bool
    movement: int
    sight_range: int
    profiles: list[ProfileDocument]
    weapon_ids: list[int]
    equipment_ids: list[int]


class WeaponDocument(TypedDict):
    """Die Werte einer Waffe."""

    id: int
    name: str
    weapon_class: str
    shots: int
    strength: int
    min_range: int
    max_range: int
    armor_penetration: int
    requires_preparation: bool
    indirect_fire: bool
    cost: int


class EquipmentDocument(TypedDict):
    """Ein Gegenstand mit seinen Modifikatoren."""

    id: int
    name: str
    cost: int
    health_modifier: int
    armor_modifier: int
    toughness_modifier: int
    strength_modifier: int
    accuracy_modifier: int
    weapon_shots_modifier: int
    weapon_strength_modifier: int
    weapon_range_modifier: int
    weapon_armor_penetration_modifier: int


class SpeciesDocument(TypedDict):
    """Eine Spezies mit allem, was der Katalog zu ihr enthaelt, je Liste nach Namen sortiert."""

    name: str
    unit_types: list[UnitTypeDocument]
    weapons: list[WeaponDocument]
    equipment: list[EquipmentDocument]


def species_with_catalog() -> QuerySet[Species]:
    """Alle Spezies, nach Namen sortiert, samt ihrem Katalog und den Einschraenkungen, wer was tragen darf.

    Returns:
        Eine Abfrage, die alles vorab laedt: Auch Weapon.allows und Equipment.allows
        fragen danach nicht mehr nach.
    """
    return Species.objects.prefetch_related(
        "unit_types__profiles",
        "weapons__unit_types",
        "weapons__profiles",
        "equipment__unit_types",
        "equipment__profiles",
    )


def species_names() -> list[str]:
    """Die Namen aller Spezies, sortiert, aus dem Cache, wenn sie dort stehen."""
    return cached(CATALOG_AREA, "names", _stored_names, lambda: settings.CACHE_FACTIONS_SECONDS)


def species_catalog(name: str) -> SpeciesDocument:
    """Laedt den Katalog einer Spezies, aus dem Cache, wenn er dort steht.

    Args:
        name: Ihr Name, genau wie im Katalog.

    Returns:
        Die Spezies mit Einheitentypen, Waffen und Ausruestung.

    Raises:
        NotFound: Es gibt keine Spezies mit diesem Namen.
    """
    # Ein unbekannter Name wirft und wird nicht gespeichert, erfundene fuellen den Cache also nicht.
    return cached(
        CATALOG_AREA, f"species:{name}", lambda: _stored_catalog(name), lambda: settings.CACHE_FACTIONS_SECONDS
    )


def catalog_changed() -> None:
    """Verwirft, was vom Katalog im Cache steht; nach jeder Aenderung an einem seiner Eintraege aufzurufen."""
    invalidate(CATALOG_AREA)


def _stored_names() -> list[str]:
    return list(Species.objects.order_by("name").values_list("name", flat=True))


def _stored_catalog(name: str) -> SpeciesDocument:
    species: Species | None = _species_named(name)
    if species is None:
        raise NotFound(f"„{name}“ steht nicht im Armeekatalog.")
    weapons: list[Weapon] = list(species.weapons.all())
    equipment: list[Equipment] = list(species.equipment.all())
    return {
        "name": species.name,
        "unit_types": [_unit_type_document(entry, weapons, equipment) for entry in species.unit_types.all()],
        "weapons": [_weapon_document(weapon) for weapon in weapons],
        "equipment": [_equipment_document(item) for item in equipment],
    }


def _species_named(name: str) -> Species | None:
    # Postgres nimmt ein Nullbyte in keinem Text an, die Abfrage scheiterte mit einem DataError.
    if "\0" in name:
        return None
    return species_with_catalog().filter(name=name).first()


def _unit_type_document(unit_type: UnitType, weapons: list[Weapon], equipment: list[Equipment]) -> UnitTypeDocument:
    profiles: list[EntityProfile] = list(unit_type.profiles.all())
    return {
        "id": unit_type.pk,
        "name": unit_type.name,
        "min_entities": unit_type.min_entities,
        "max_entities": unit_type.max_entities,
        "max_heavy_weapons": unit_type.max_heavy_weapons,
        "max_super_heavy_weapons": unit_type.max_super_heavy_weapons,
        "transport_capacity": unit_type.transport_capacity,
        "can_capture_objectives": unit_type.can_capture_objectives,
        "movement": unit_type.movement,
        "sight_range": unit_type.sight_range,
        "profiles": [_profile_document(profile) for profile in profiles],
        "weapon_ids": _carried_weapon_ids(unit_type, profiles, weapons),
        "equipment_ids": _carried_equipment_ids(profiles, equipment),
    }


def _carried_weapon_ids(unit_type: UnitType, profiles: list[EntityProfile], weapons: list[Weapon]) -> list[int]:
    return [weapon.pk for weapon in weapons if _can_carry_weapon(unit_type, profiles, weapon)]


def _carried_equipment_ids(profiles: list[EntityProfile], equipment: list[Equipment]) -> list[int]:
    return [item.pk for item in equipment if _can_carry_equipment(profiles, item)]


def _can_carry_weapon(unit_type: UnitType, profiles: list[EntityProfile], weapon: Weapon) -> bool:
    key: WeaponKey = _KEY_OF_WEAPON_CLASS[weapon.weapon_class]
    if key in UNIT_WEAPON_LIMITS and UNIT_WEAPON_LIMITS[key](unit_type) == 0:
        return False
    return any(ENTITY_WEAPON_CLASSES[key][1](profile) > 0 and weapon.allows(profile) for profile in profiles)


def _can_carry_equipment(profiles: list[EntityProfile], item: Equipment) -> bool:
    return any(profile.equipment_slots > 0 and item.allows(profile) for profile in profiles)


def _profile_document(profile: EntityProfile) -> ProfileDocument:
    return {
        "id": profile.pk,
        "name": profile.name,
        "health": profile.health,
        "armor": profile.armor,
        "toughness": profile.toughness,
        "strength": profile.strength,
        "accuracy": profile.accuracy,
        "equipment_slots": profile.equipment_slots,
        "weapon_slots": profile.weapon_slots,
        "heavy_weapon_slots": profile.heavy_weapon_slots,
        "super_heavy_weapon_slots": profile.super_heavy_weapon_slots,
        "cost": profile.cost,
        "min_count": profile.min_count,
        "max_count": profile.max_count,
    }


def _weapon_document(weapon: Weapon) -> WeaponDocument:
    return {
        "id": weapon.pk,
        "name": weapon.name,
        "weapon_class": weapon.weapon_class,
        "shots": weapon.shots,
        "strength": weapon.strength,
        "min_range": weapon.min_range,
        "max_range": weapon.max_range,
        "armor_penetration": weapon.armor_penetration,
        "requires_preparation": weapon.requires_preparation,
        "indirect_fire": weapon.indirect_fire,
        "cost": weapon.cost,
    }


def _equipment_document(item: Equipment) -> EquipmentDocument:
    return {
        "id": item.pk,
        "name": item.name,
        "cost": item.cost,
        "health_modifier": item.health_modifier,
        "armor_modifier": item.armor_modifier,
        "toughness_modifier": item.toughness_modifier,
        "strength_modifier": item.strength_modifier,
        "accuracy_modifier": item.accuracy_modifier,
        "weapon_shots_modifier": item.weapon_shots_modifier,
        "weapon_strength_modifier": item.weapon_strength_modifier,
        "weapon_range_modifier": item.weapon_range_modifier,
        "weapon_armor_penetration_modifier": item.weapon_armor_penetration_modifier,
    }
