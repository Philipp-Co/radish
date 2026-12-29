"""
Die Seiten der Fraktionen: Werte aus dem Armeekatalog, Texte und Bilder aus den Artikeln,
zusammengefuehrt ueber die Namen. Nur diese Datei kennt beide Seiten; weder der Katalog
noch die Artikel wissen voneinander.
"""

from typing import TypedDict
from uuid import UUID

from api.domain.armies.catalog import (
    EquipmentDocument,
    SpeciesDocument,
    UnitTypeDocument,
    WeaponDocument,
    species_catalog,
    species_names,
)
from api.domain.fraktionen.articles import articles_of, banner_ids


class Fluff(TypedDict):
    """Was ein Admin zu einem Eintrag gepflegt hat; ohne Artikel ist der Text leer und das Bild None."""

    text: str
    image_id: UUID | None


class FactionDocument(TypedDict):
    """Eine Fraktion in der Liste; image_id ist ihr Banner."""

    name: str
    image_id: UUID | None


class UnitPageDocument(UnitTypeDocument, Fluff):
    """Eine Einheit mit Werten, Text und Bild."""


class WeaponPageDocument(WeaponDocument, Fluff):
    """Eine Waffe mit Werten, Text und Bild."""


class EquipmentPageDocument(EquipmentDocument, Fluff):
    """Ein Gegenstand mit Modifikatoren, Text und Bild."""


class FactionPageDocument(Fluff):
    """Eine Fraktion mit ihrem ganzen Arsenal; die Einheiten nennen Waffen und Gegenstaende nur mit ihrer Id."""

    name: str
    units: list[UnitPageDocument]
    weapons: list[WeaponPageDocument]
    equipment: list[EquipmentPageDocument]


# Je Art und Name, wie im Artikel eingetragen; der Name ist bei der Fraktion selbst leer.
_FluffByEntry = dict[tuple[str, str], Fluff]


def faction_list() -> list[FactionDocument]:
    """Alle Fraktionen des Armeekatalogs, nach Namen sortiert, auch die ohne Artikel."""
    banners: dict[str, UUID | None] = banner_ids()
    return [{"name": name, "image_id": banners.get(name)} for name in species_names()]


def faction_page(name: str) -> FactionPageDocument:
    """Stellt die Seite einer Fraktion zusammen.

    Args:
        name: Ihr Name, genau wie im Armeekatalog.

    Returns:
        Alles, was der Katalog zu ihr enthaelt, mit den Artikeln dazu. Ein Artikel, zu
        dem der Katalog nichts enthaelt, fehlt.

    Raises:
        NotFound: Der Armeekatalog kennt keine Fraktion mit diesem Namen.
    """
    species: SpeciesDocument = species_catalog(name)
    fluff: _FluffByEntry = _fluff_by_entry(name)
    return {
        "name": species["name"],
        **_fluff_of(fluff, "faction", ""),
        "units": [{**unit, **_fluff_of(fluff, "unit", unit["name"])} for unit in species["unit_types"]],
        "weapons": [{**weapon, **_fluff_of(fluff, "weapon", weapon["name"])} for weapon in species["weapons"]],
        "equipment": [{**item, **_fluff_of(fluff, "equipment", item["name"])} for item in species["equipment"]],
    }


def _fluff_by_entry(faction: str) -> _FluffByEntry:
    return {
        (article["kind"], article["name"]): {"text": article["text"], "image_id": article["image_id"]}
        for article in articles_of(faction)
    }


def _fluff_of(fluff: _FluffByEntry, kind: str, name: str) -> Fluff:
    return fluff.get((kind, name), {"text": "", "image_id": None})
