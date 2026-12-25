"""
Die Liste der Lizenzen: Admins fuegen Eintraege hinzu und entfernen sie, lesen
kann sie jeder. Das Modul kennt kein anderes Subsystem (ADR 5); aus api
importiert es nur seine Tabelle und die fachlichen Fehler.
"""

import logging
from typing import TypedDict

from api.domain.errors import NotFound
from api.lizenzen.models import License

logger = logging.getLogger(__name__)


class LicenseDocument(TypedDict):
    """Eine Lizenz, wie sie die API liefert."""

    id: int
    name: str
    usage: str
    license: str
    license_url: str


def all_documents() -> list[LicenseDocument]:
    """Liest alle Lizenzen.

    Returns:
        Die Lizenzen in der Reihenfolge, in der sie hinzugefuegt wurden.
    """
    return [_document(entry) for entry in License.objects.order_by("id")]


def add_license(name: str, usage: str, license_name: str, license_url: str) -> LicenseDocument:
    """Fuegt eine Lizenz am Ende der Liste hinzu.

    Args:
        name: Die Schrift oder Bibliothek; Laenge und Leere aller Werte prueft der Serializer.
        usage: Wofuer radish sie benutzt.
        license_name: Name der Lizenz, z.B. "MIT".
        license_url: Adresse des Lizenztexts, geprueft vom Serializer.

    Returns:
        Die gespeicherte Lizenz.
    """
    entry: License = License.objects.create(name=name, usage=usage, license=license_name, license_url=license_url)
    logger.info("Lizenz %d hinzugefuegt.", entry.id)
    return _document(entry)


def remove_license(license_id: int) -> None:
    """Entfernt eine Lizenz.

    Args:
        license_id: Id der Lizenz.

    Raises:
        NotFound: Es gibt keine Lizenz mit dieser Id.
    """
    deleted: int
    deleted, _ = License.objects.filter(id=license_id).delete()
    if not deleted:
        raise NotFound("Diese Lizenz gibt es nicht.")
    logger.info("Lizenz %d entfernt.", license_id)


def _document(entry: License) -> LicenseDocument:
    return {
        "id": entry.id,
        "name": entry.name,
        "usage": entry.usage,
        "license": entry.license,
        "license_url": entry.license_url,
    }
