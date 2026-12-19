"""
Die Regeln des Katalogs fuer eine Armee: alles in ihr gehoert zu ihrer Spezies,
die Entitaeten passen zum Einheitentyp und seinen Profilen, und Waffen und
Ausruestung passen in die Slots. Ein Verstoss ist ein Invalid mit einer Meldung,
die die Einheit und Entitaet nennt; die Reihenfolge der Pruefungen bestimmt,
welche Meldung kommt.

Was eine Armee kosten darf, haengt am Spiel und steht in usage.py.
"""

from collections import Counter
from collections.abc import Callable

from django.db.models import QuerySet

from api.domain.armies.draft import ENTITY_WEAPON_CLASSES, ArmyDraft, EntityDraft, UnitDraft, WeaponKey
from api.domain.errors import Invalid
from api.models import (
    MAX_UNIT_ENTITIES,
    MAX_WEAPONS_PER_ENTITY,
    Army,
    EntityProfile,
    Equipment,
    Player,
    Species,
    UnitType,
    Weapon,
    WeaponClass,
)

# Hoechstzahl je Einheit (am Einheitentyp) fuer die Klassen, die eine haben
# -- ueber alle Entitaeten zusammen, zusaetzlich zu deren Slots.
UNIT_WEAPON_LIMITS: dict[WeaponKey, Callable[[UnitType], int | None]] = {
    "heavy_weapons": lambda unit_type: unit_type.max_heavy_weapons,
    "super_heavy_weapons": lambda unit_type: unit_type.max_super_heavy_weapons,
}


def check_name_free(player: Player, name: str, army: Army | None = None) -> None:
    """Ein Armeename gilt je Spieler nur einmal; "army" ist die, die gerade umbenannt wird."""
    armies: QuerySet[Army] = Army.objects.filter(player=player, name=name)
    if army is not None:
        armies = armies.exclude(pk=army.pk)
    if armies.exists():
        raise Invalid("Es gibt bereits eine Armee mit diesem Namen.", field="name")


def check_army(draft: ArmyDraft) -> None:
    """Prueft jede Einheit der Armee gegen den Katalog; wirft Invalid beim ersten Verstoss."""
    species: Species = draft["species"]
    number: int
    unit: UnitDraft
    for number, unit in enumerate(draft["units"], start=1):
        _validate_unit(species, unit, f"Einheit {number}")


def _validate_unit(species: Species, unit: UnitDraft, label: str) -> None:
    """Prueft eine Einheit gegen den Katalog; die Reihenfolge bestimmt die Fehlermeldung."""
    unit_type: UnitType = unit["unit_type"]
    if unit_type.species_id != species.id:
        raise Invalid(
            f"{label}: Einheitentyp {unit_type.name} gehoert nicht zur Spezies {species.name}."
        )

    entities: list[EntityDraft] = unit["entities"]
    lower: int = unit_type.min_entities
    upper: int = min(unit_type.max_entities, MAX_UNIT_ENTITIES)
    if not lower <= len(entities) <= upper:
        raise Invalid(
            f"{label}: {unit_type.name} braucht {lower} bis {upper} Entitaeten, "
            f"hat aber {len(entities)}."
        )

    profile_counts: Counter[int] = Counter()
    number: int
    entity: EntityDraft
    for number, entity in enumerate(entities, start=1):
        _validate_entity(species, unit_type, entity, f"{label}, Entitaet {number}")
        profile_counts[entity["profile"].id] += 1

    _validate_unit_weapon_limits(unit_type, entities, label)
    _validate_profile_counts(unit_type, profile_counts, label)


def _validate_entity(species: Species, unit_type: UnitType, entity: EntityDraft, label: str) -> None:
    """Profil, Waffen und Ausruestung einer Entitaet."""
    profile: EntityProfile = entity["profile"]
    if profile.unit_type_id != unit_type.id:
        raise Invalid(
            f"{label}: Profil {profile.name} gehoert nicht zu {unit_type.name}."
        )
    _validate_entity_weapons(species, profile, entity, label)
    _validate_entity_equipment(species, profile, entity, label)


def _validate_entity_weapons(
    species: Species, profile: EntityProfile, entity: EntityDraft, label: str
) -> None:
    """Je Waffenklasse: Slots des Profils, Klasse und Spezies jeder Waffe."""
    _validate_entity_weapon_total(entity, label)
    key: WeaponKey
    weapon_class: WeaponClass
    slots_of: Callable[[EntityProfile], int]
    class_label: str
    weapon: Weapon
    for key, (weapon_class, slots_of, class_label) in ENTITY_WEAPON_CLASSES.items():
        weapons: list[Weapon] = entity[key]
        # pylint leitet den Typ aus dem Tupel in ENTITY_WEAPON_CLASSES nicht ab;
        # slots_of ist dort als Callable[[EntityProfile], int] annotiert.
        # pylint: disable-next=not-callable
        slots: int = slots_of(profile)
        if len(weapons) > slots:
            raise Invalid(
                f"{label}: {profile.name} hat nur {slots} Slots fuer "
                f"{class_label}n, bekommt aber {len(weapons)}."
            )
        for weapon in weapons:
            _validate_weapon(species, weapon, weapon_class, class_label, label)
            _validate_carrier(profile, weapon, label)


def _validate_entity_weapon_total(entity: EntityDraft, label: str) -> None:
    """
    Alle Waffen einer Entitaet zusammen, gleich welcher Klasse, hoechstens
    MAX_WEAPONS_PER_ENTITY (RAD_UNIT_MAX_WEAPONS). Geprueft vor den Slots:
    auch ein Profil aus der Zeit vor der Grenze, mit mehr Slots, als das Spiel
    kennt, darf keine Armee ergeben, die die Spielinstanz beim Start ablehnt.
    """
    total: int = sum(len(entity[key]) for key in ENTITY_WEAPON_CLASSES)
    if total > MAX_WEAPONS_PER_ENTITY:
        raise Invalid(
            f"{label}: hoechstens {MAX_WEAPONS_PER_ENTITY} Waffen je Entitaet, "
            f"gleich welcher Klasse, sind aber {total}."
        )


def _validate_weapon(
    species: Species, weapon: Weapon, weapon_class: WeaponClass, class_label: str, label: str
) -> None:
    """Erst die Klasse, dann die Spezies einer einzelnen Waffe."""
    if weapon.weapon_class != weapon_class:
        raise Invalid(
            f"{label}: {weapon.name} ist keine {class_label} "
            f"({weapon.get_weapon_class_display()})."
        )
    if weapon.species_id != species.id:
        raise Invalid(
            f"{label}: {weapon.name} gehoert nicht zur Spezies "
            f"{species.name}."
        )


def _validate_entity_equipment(
    species: Species, profile: EntityProfile, entity: EntityDraft, label: str
) -> None:
    """Ausruestungsslots des Profils, jeder Gegenstand nur einmal, dann jeder einzeln."""
    equipment: list[Equipment] = entity["equipment"]
    if len(equipment) > profile.equipment_slots:
        raise Invalid(
            f"{label}: {profile.name} hat nur "
            f"{profile.equipment_slots} Ausruestungsslots."
        )
    _validate_equipment_once(equipment, label)
    item: Equipment
    for item in equipment:
        _validate_equipment_item(species, profile, item, label)


def _validate_equipment_once(equipment: list[Equipment], label: str) -> None:
    """Jeder Gegenstand hoechstens einmal je Entitaet (siehe UnitEntityEquipment)."""
    twice: list[str] = sorted(
        {item.name for item, count in Counter(equipment).items() if count > 1}
    )
    if twice:
        raise Invalid(
            f"{label}: jeder Gegenstand nur einmal je Entitaet, doppelt: {', '.join(twice)}."
        )


def _validate_equipment_item(species: Species, profile: EntityProfile, item: Equipment, label: str) -> None:
    """Erst die Spezies, dann ob das Profil den Gegenstand tragen darf."""
    if item.species_id != species.id:
        raise Invalid(
            f"{label}: {item.name} gehoert nicht zur Spezies {species.name}."
        )
    _validate_carrier(profile, item, label)


def _validate_carrier(profile: EntityProfile, entry: Weapon | Equipment, label: str) -> None:
    """Ob das Profil die Waffe bzw. den Gegenstand tragen darf (ProfileRestricted.allows)."""
    if not entry.allows(profile):
        raise Invalid(
            f"{label}: {profile.name} darf {entry.name} nicht tragen."
        )


def _validate_unit_weapon_limits(unit_type: UnitType, entities: list[EntityDraft], label: str) -> None:
    """Hoechstzahl schwerer bzw. super-schwerer Waffen ueber alle Entitaeten der Einheit."""
    key: WeaponKey
    limit_of: Callable[[UnitType], int | None]
    for key, limit_of in UNIT_WEAPON_LIMITS.items():
        limit: int | None = limit_of(unit_type)
        if limit is None:
            continue
        count: int = sum(len(entity[key]) for entity in entities)
        if count > limit:
            class_label: str = ENTITY_WEAPON_CLASSES[key][2]
            raise Invalid(
                f"{label}: {unit_type.name} darf hoechstens {limit} {class_label}n "
                f"fuehren, hat aber {count}."
            )


def _validate_profile_counts(unit_type: UnitType, profile_counts: Counter[int], label: str) -> None:
    """Wie viele Entitaeten je Profil die Einheit haben darf (min_count/max_count)."""
    profile: EntityProfile
    for profile in unit_type.profiles.all():
        count: int = profile_counts[profile.id]
        if not profile.min_count <= count <= profile.max_count:
            raise Invalid(
                f"{label}: {unit_type.name} braucht {profile.min_count} bis "
                f"{profile.max_count} Entitaeten mit Profil {profile.name}, hat aber {count}."
            )
