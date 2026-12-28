"""
Eine Armee anlegen oder ersetzen. Der Editor schickt immer den vollstaendigen
Stand -- beim Ersetzen werden die Einheiten deshalb neu angelegt statt einzeln
abgeglichen. Die Regeln (rules.check_army) prueft vorher die Schnittstelle.
"""

from django.db import IntegrityError, connection, transaction
from django.db.models.deletion import ProtectedError

from api.domain.armies.draft import ENTITY_WEAPON_CLASSES, ArmyDraft, EntityDraft, UnitDraft, WeaponKey
from api.domain.errors import Conflict
from api.models import Army, Player, Unit, UnitEntity, UnitEntityEquipment, UnitEntityWeapon, Weapon, WeaponClass


def create_army(player: Player, draft: ArmyDraft) -> Army:
    """Legt die Armee samt Einheiten fuer den Spieler an.

    Args:
        player: Der Besitzer.
        draft: Der Stand aus dem Editor, schon gegen den Katalog geprueft.

    Returns:
        Die neue Armee.

    Raises:
        Conflict: Ein Katalogeintrag daraus wurde seit der Pruefung geloescht.
    """
    with transaction.atomic():
        army: Army = Army.objects.create(player=player, name=draft["name"], species=draft["species"])
        _create_units(army, draft["units"])
        _check_catalog_unchanged()
    return army


def replace_army(army: Army, draft: ArmyDraft) -> Army:
    """Ersetzt Namen, Spezies und alle Einheiten.

    Steckt die Armee in einem Spiel, darf sie nicht geaendert werden -- das
    prueft vorher usage.army_for_change, das sie dafuer sperrt.

    Args:
        army: Die gesperrte Armee; wird geaendert.
        draft: Der Stand aus dem Editor, schon gegen den Katalog geprueft.

    Returns:
        Dieselbe Armee.

    Raises:
        Conflict: Ein Katalogeintrag daraus wurde seit der Pruefung geloescht.
    """
    with transaction.atomic():
        army.name = draft["name"]
        army.species = draft["species"]
        army.save(update_fields=["name", "species"])
        army.units.all().delete()
        _create_units(army, draft["units"])
        _check_catalog_unchanged()
    return army


def delete_army(army: Army) -> None:
    """
    Loescht die Armee samt Einheiten -- gesperrt und geprueft vorher durch
    usage.army_for_change. Verweist doch ein Spiel auf sie, meldet das
    PROTECT an Game.host_army/second_player_army als zweite Sicherung: Conflict.
    """
    try:
        army.delete()
    except ProtectedError as exc:
        raise Conflict("Die Armee wird in einem Spiel verwendet.") from exc


def _check_catalog_unchanged() -> None:
    # Postgres prueft Djangos Fremdschluessel sonst erst beim Commit, und der
    # liegt beim Ersetzen in der View. Loescht gerade jemand einen Eintrag,
    # wartet die Pruefung auf ihn.
    try:
        connection.check_constraints()
    except IntegrityError as exc:
        raise Conflict("Der Katalog hat sich gerade geändert. Bitte lade die Seite neu.") from exc


def _create_units(army: Army, units: list[UnitDraft]) -> None:
    unit_position: int
    unit_data: UnitDraft
    entity_position: int
    entity_data: EntityDraft
    for unit_position, unit_data in enumerate(units):
        unit: Unit = Unit.objects.create(
            army=army, position=unit_position, unit_type=unit_data["unit_type"]
        )
        for entity_position, entity_data in enumerate(unit_data["entities"]):
            _create_entity(unit, entity_position, entity_data)


def _create_entity(unit: Unit, position: int, entity_data: EntityDraft) -> None:
    """Eine Entitaet samt Waffen und Ausruestung (je ein bulk_create)."""
    entity: UnitEntity = UnitEntity.objects.create(
        unit=unit, position=position, profile=entity_data["profile"]
    )
    weapon_slots: list[UnitEntityWeapon] = []
    key: WeaponKey
    weapon_class: WeaponClass
    slot: int
    weapon: Weapon
    for key, (weapon_class, _, _) in ENTITY_WEAPON_CLASSES.items():
        for slot, weapon in enumerate(entity_data[key]):
            weapon_slots.append(UnitEntityWeapon(entity=entity, weapon_class=weapon_class, slot=slot, weapon=weapon))
    UnitEntityWeapon.objects.bulk_create(weapon_slots)
    UnitEntityEquipment.objects.bulk_create(
        UnitEntityEquipment(entity=entity, slot=slot, equipment=item)
        for slot, item in enumerate(entity_data["equipment"])
    )
