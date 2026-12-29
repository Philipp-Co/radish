"""
Die nummerierten Listen auf der Regelseite des Forums. Alle Ablaeufe gelten fuer jede
Liste gleich; welche gemeint ist, sagt das Model. Forum-Admins pflegen sie und vergeben
die Nummern, lesen kann sie jeder Benutzer des Forums. Wer was darf, prueft die
Interface-Schicht. Die Listen haengen an keiner anderen Tabelle und nicht aneinander,
auch nicht in der Sperrreihenfolge des Forums.
"""

import logging
from typing import TypedDict

from django.conf import settings
from django.db import IntegrityError, transaction

from api.domain.caching import cached, invalidate
from api.domain.errors import Conflict, NotFound
from api.models.forum import NumberedEntry

logger = logging.getLogger(__name__)

# Der Cache-Bereich der ganzen Regelseite: beide Listen und der Text (rules_intro.py).
RULES_AREA: str = "forum.rules"


class NumberedEntryDocument(TypedDict):
    """Ein Eintrag einer Liste, wie ihn die API liefert."""

    id: int
    number: int
    name: str
    description: str


def all_entries(model: type[NumberedEntry]) -> list[NumberedEntryDocument]:
    """Laedt eine Liste, aus dem Cache, wenn sie dort steht.

    Args:
        model: Das Model der Liste.

    Returns:
        Alle Eintraege, nach ihrer Nummer sortiert.
    """
    return cached(
        RULES_AREA, model.__name__, lambda: _stored_entries(model), lambda: settings.CACHE_FORUM_RULES_SECONDS
    )


def create_entry(model: type[NumberedEntry], number: int, name: str, description: str) -> NumberedEntryDocument:
    """Legt einen Eintrag an.

    Args:
        model: Das Model der Liste.
        number: Die Nummer, unter der er steht; die Grenzen prueft der Serializer.
        name: Der Name; Laenge und Leere prueft der Serializer.
        description: Die Beschreibung, reiner Text; geprueft wie der Name.

    Returns:
        Der gespeicherte Eintrag.

    Raises:
        Conflict: Die Nummer (Feld "number") oder der Name (Feld "name") ist in
            dieser Liste vergeben; sind es beide, wird die Nummer gemeldet.
    """
    entry: NumberedEntry = model(number=number, name=name, description=description)
    _save(entry)
    invalidate(RULES_AREA)
    logger.info("%s %d angelegt.", model.label, entry.pk)
    return _document(entry)


def update_entry(
    model: type[NumberedEntry], entry_id: int, number: int, name: str, description: str
) -> NumberedEntryDocument:
    """Ersetzt Nummer, Name und Beschreibung; die anderen Eintraege behalten ihre Nummer.

    Args:
        model: Das Model der Liste.
        entry_id: Id des Eintrags.
        number: Die neue Nummer, geprueft wie bei create_entry.
        name: Der neue Name, geprueft wie bei create_entry.
        description: Die neue Beschreibung, geprueft wie bei create_entry.

    Returns:
        Der geaenderte Eintrag.

    Raises:
        NotFound: Es gibt in dieser Liste keinen Eintrag mit dieser Id.
        Conflict: Ein anderer hat die Nummer oder den Namen, wie bei create_entry.
    """
    with transaction.atomic():
        # Gesperrt: save() legte einen gleichzeitig geloeschten Eintrag sonst wieder an.
        entry: NumberedEntry | None = model.objects.select_for_update(no_key=True).filter(pk=entry_id).first()
        if entry is None:
            raise _not_found(model)
        entry.number = number
        entry.name = name
        entry.description = description
        _save(entry)
        invalidate(RULES_AREA)
    logger.info("%s %d geaendert.", model.label, entry_id)
    return _document(entry)


def delete_entry(model: type[NumberedEntry], entry_id: int) -> None:
    """Loescht einen Eintrag, endgueltig; die anderen behalten ihre Nummer.

    Args:
        model: Das Model der Liste.
        entry_id: Id des Eintrags.

    Raises:
        NotFound: Es gibt in dieser Liste keinen Eintrag mit dieser Id.
    """
    deleted: int
    deleted, _ = model.objects.filter(pk=entry_id).delete()
    if not deleted:
        raise _not_found(model)
    invalidate(RULES_AREA)
    logger.info("%s %d geloescht.", model.label, entry_id)


def _stored_entries(model: type[NumberedEntry]) -> list[NumberedEntryDocument]:
    return [_document(entry) for entry in model.objects.order_by("number")]


def _document(entry: NumberedEntry) -> NumberedEntryDocument:
    return {"id": entry.pk, "number": entry.number, "name": entry.name, "description": entry.description}


def _save(entry: NumberedEntry) -> None:
    try:
        # Eigener Savepoint: nach dem Fehler bleibt die umgebende Transaktion
        # benutzbar, _conflict fragt darin noch nach.
        with transaction.atomic():
            entry.save()
    except IntegrityError as error:
        raise _conflict(entry) from error


def _conflict(entry: NumberedEntry) -> Conflict:
    if type(entry).objects.filter(number=entry.number).exclude(pk=entry.pk).exists():
        return Conflict(f"Eine {entry.label} mit dieser Nummer gibt es schon.", field="number")
    return Conflict(f"Eine {entry.label} mit diesem Namen gibt es schon.", field="name")


def _not_found(model: type[NumberedEntry]) -> NotFound:
    return NotFound(f"Diese {model.label} gibt es nicht.")
