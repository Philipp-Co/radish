"""
Einen Eintrag des Armeekatalogs loeschen, auch wenn Armeen ihn benutzen: was auf
ihn verweist, verschwindet mit ihm. Die Models schuetzen Verwendetes weiter mit
PROTECT, damit das nur hier geschieht.

Spiele bleiben unberuehrt: eine Armee, mit der gerade gespielt wird, loescht
niemand, auch nicht samt ihrer Spezies.
"""

import logging
from typing import TypedDict

from django.db import IntegrityError, connection, transaction
from django.db.models import Count, Model, ProtectedError, Q, QuerySet

from api.domain.armies.catalog import catalog_changed
from api.domain.errors import Conflict
from api.models import (
    Army,
    EntityProfile,
    Equipment,
    Game,
    Species,
    Unit,
    UnitEntity,
    UnitEntityEquipment,
    UnitEntityWeapon,
    UnitType,
    Weapon,
)

logger = logging.getLogger(__name__)

CatalogEntry = Species | UnitType | EntityProfile | Weapon | Equipment

# Was vor einem Eintrag verschwindet, in dieser Reihenfolge: die Zeilen und ihr
# Feld, das auf ihn verweist. Die Armeen stehen vor den Eintraegen einer Spezies,
# weil ihre Einheiten diese benutzen.
_DEPENDENTS: dict[type[Model], tuple[tuple[QuerySet[Model], str], ...]] = {
    Species: (
        (Army.objects.all(), "species"),
        (Weapon.objects.all(), "species"),
        (Equipment.objects.all(), "species"),
        (UnitType.objects.all(), "species"),
    ),
    UnitType: ((Unit.objects.all(), "unit_type"),),
    EntityProfile: ((UnitEntity.objects.all(), "profile"),),
    Weapon: ((UnitEntityWeapon.objects.all(), "weapon"),),
    Equipment: ((UnitEntityEquipment.objects.all(), "equipment"),),
}

# Der Weg von einer Armee zu den Eintraegen, die sie benutzt.
_PATH_FROM_ARMY: dict[type[Model], str] = {
    Species: "species",
    UnitType: "units__unit_type",
    EntityProfile: "units__entities__profile",
    Weapon: "units__entities__weapons__weapon",
    Equipment: "units__entities__equipment__equipment",
}


class RemovalImpact(TypedDict):
    """Was das Loeschen eines Katalogeintrags bewirkt.

    games zaehlt die Spiele, in der Lobby oder laufend, mit einer betroffenen
    Armee. opened_entries nennt Waffen und Ausruestung, die mit dem Eintrag ihren
    letzten erlaubten Traeger verlieren: danach darf sie jede Entitaet der Spezies
    tragen (ProfileRestricted.allows).
    """

    armies: int
    players: int
    games: int
    opened_entries: list[str]


def removal_impact(entry: CatalogEntry) -> RemovalImpact:
    """Sagt vorher, was remove_entry mit diesem Eintrag bewirkt.

    Args:
        entry: Der Eintrag; bleibt unveraendert.

    Returns:
        Der Stand von jetzt. Bis zum Loeschen kann er sich aendern.
    """
    armies: QuerySet[Army] = _armies_using(entry)
    return {
        "armies": armies.count(),
        "players": armies.aggregate(players=Count("player", distinct=True))["players"],
        "games": Game.objects.filter(Q(host_army__in=armies) | Q(second_player_army__in=armies)).count(),
        "opened_entries": _opened_by_removing(entry),
    }


def remove_entry(entry: CatalogEntry) -> None:
    """Loescht einen Katalogeintrag samt allem, was in den Armeen auf ihn verweist.

    Waffen und Ausruestung verschwinden aus ihren Slots, mit einem Profil seine
    Entitaeten, mit einem Einheitentyp seine Einheiten, mit einer Spezies ihre
    Armeen und ihr ganzer Katalog. Eine Einheit ohne Entitaeten verschwindet auch;
    eine leere Armee bleibt.

    Der Eintrag selbst wird zuletzt geloescht: wer gerade eine Armee mit ihm
    speichert, braucht ihn bis dahin noch und wartet nicht auf dieses Loeschen.

    Args:
        entry: Der Eintrag; danach geloescht.

    Raises:
        Conflict: Eine Armee der Spezies steckt in einem Spiel, oder jemand hat
            gerade eine Armee mit dem Eintrag gespeichert. Geloescht ist dann nichts.
    """
    kind: str = type(entry).__name__
    entry_id: int = entry.pk
    armies: int = _armies_using(entry).count()
    try:
        with transaction.atomic():
            _delete_with_dependents(entry)
            # Postgres prueft Djangos Fremdschluessel sonst erst beim Commit.
            connection.check_constraints()
            catalog_changed()
    except (ProtectedError, IntegrityError) as exc:
        raise Conflict(
            f"„{entry}“ wird gerade in einem Spiel oder beim Speichern einer Armee verwendet. "
            "Bitte versuche es später noch einmal."
        ) from exc
    logger.info("Katalogeintrag %s %d geloescht, %d Armeen betroffen.", kind, entry_id, armies)


def _armies_using(entry: CatalogEntry) -> QuerySet[Army]:
    return Army.objects.filter(**{_PATH_FROM_ARMY[type(entry)]: entry}).distinct()


def _opened_by_removing(entry: CatalogEntry) -> list[str]:
    # Nur Einheitentypen und Profile sind Traeger; mit einer Spezies verschwinden
    # auch ihre Waffen und ihre Ausruestung.
    if isinstance(entry, UnitType):
        return _only_carried_by([entry.pk], list(entry.profiles.values_list("pk", flat=True)))
    if isinstance(entry, EntityProfile):
        return _only_carried_by([], [entry.pk])
    return []


def _only_carried_by(unit_type_ids: list[int], profile_ids: list[int]) -> list[str]:
    going: Q = Q(unit_types__in=unit_type_ids) | Q(profiles__in=profile_ids)
    staying: Q = Q(unit_types__in=UnitType.objects.exclude(pk__in=unit_type_ids)) | Q(
        profiles__in=EntityProfile.objects.exclude(pk__in=profile_ids)
    )
    weapons: QuerySet[Weapon] = Weapon.objects.filter(going).exclude(pk__in=Weapon.objects.filter(staying))
    equipment: QuerySet[Equipment] = Equipment.objects.filter(going).exclude(pk__in=Equipment.objects.filter(staying))
    return sorted({*weapons.values_list("name", flat=True), *equipment.values_list("name", flat=True)})


def _delete_with_dependents(entry: CatalogEntry) -> None:
    rows: QuerySet[Model]
    field: str
    for rows, field in _DEPENDENTS[type(entry)]:
        rows.filter(**{field: entry}).delete()
    if isinstance(entry, EntityProfile):
        Unit.objects.filter(unit_type=entry.unit_type_id, entities=None).delete()
    entry.delete()
