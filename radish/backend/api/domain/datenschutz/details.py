"""
Die Werte der Datenschutzseite: Admins aendern sie, lesen kann sie jeder. Das
Modul kennt kein anderes Subsystem (ADR 6).
"""

import logging
from typing import TypedDict

from api.models.datenschutz import Datenschutz

logger = logging.getLogger(__name__)

# Es gibt nur eine Datenschutzseite, ihre Zeile hat immer diese Id.
DATENSCHUTZ_ID: int = 1


class DatenschutzDocument(TypedDict):
    """Alle Werte der Datenschutzseite, wie sie die API liefert; was nie gespeichert wurde, ist leer."""

    officer_name: str
    officer_email: str


def current_document() -> DatenschutzDocument:
    """Liest die Werte der Datenschutzseite.

    Returns:
        Alle Werte; vor dem ersten Speichern sind alle leer.
    """
    return _document(Datenschutz.objects.filter(id=DATENSCHUTZ_ID).first() or Datenschutz())


def update(values: dict[str, str]) -> DatenschutzDocument:
    """Speichert einzelne Werte, die uebrigen bleiben, wie sie sind.

    Args:
        values: Die neuen Werte zu ihren Feldnamen, geprueft vom Serializer; ein
            leerer String leert den Wert.

    Returns:
        Alle Werte nach dem Speichern.
    """
    datenschutz: Datenschutz
    datenschutz, _ = Datenschutz.objects.update_or_create(id=DATENSCHUTZ_ID, defaults=values)
    logger.info("Datenschutzseite geaendert.")
    return _document(datenschutz)


def _document(datenschutz: Datenschutz) -> DatenschutzDocument:
    return {"officer_name": datenschutz.officer_name, "officer_email": datenschutz.officer_email}
