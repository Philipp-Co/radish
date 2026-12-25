"""
Die Werte des Impressums: Admins aendern sie, lesen kann sie jeder. Das Modul
kennt kein anderes Subsystem (ADR 6).
"""

import logging
from typing import TypedDict

from api.models.impressum import Impressum

logger = logging.getLogger(__name__)

# Es gibt nur ein Impressum, seine Zeile hat immer diese Id.
IMPRESSUM_ID: int = 1


class ImpressumDocument(TypedDict):
    """Alle Werte des Impressums, wie sie die API liefert; was nie gespeichert wurde, ist leer."""

    name: str
    street: str
    city: str
    represented_by: str
    phone: str
    email: str
    register_court: str
    register_number: str
    vat_id: str
    responsible_name: str
    responsible_street: str
    responsible_city: str


def current_document() -> ImpressumDocument:
    """Liest das Impressum.

    Returns:
        Alle Werte; vor dem ersten Speichern sind alle leer.
    """
    return _document(Impressum.objects.filter(id=IMPRESSUM_ID).first() or Impressum())


def update(values: dict[str, str]) -> ImpressumDocument:
    """Speichert einzelne Werte, die uebrigen bleiben, wie sie sind.

    Args:
        values: Die neuen Werte zu ihren Feldnamen, geprueft vom Serializer; ein
            leerer String leert den Wert.

    Returns:
        Alle Werte nach dem Speichern.
    """
    impressum: Impressum
    impressum, _ = Impressum.objects.update_or_create(id=IMPRESSUM_ID, defaults=values)
    logger.info("Impressum geaendert.")
    return _document(impressum)


def _document(impressum: Impressum) -> ImpressumDocument:
    return {
        "name": impressum.name,
        "street": impressum.street,
        "city": impressum.city,
        "represented_by": impressum.represented_by,
        "phone": impressum.phone,
        "email": impressum.email,
        "register_court": impressum.register_court,
        "register_number": impressum.register_number,
        "vat_id": impressum.vat_id,
        "responsible_name": impressum.responsible_name,
        "responsible_street": impressum.responsible_street,
        "responsible_city": impressum.responsible_city,
    }
