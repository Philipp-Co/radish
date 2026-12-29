"""
Die Eintraege der News: Admins pflegen sie, lesen kann sie jeder, sobald ihr
Veroeffentlichungsdatum erreicht ist. Das Modul kennt kein anderes Subsystem
(ADR 6); aus api importiert es nur seine Tabelle, die fachlichen Fehler und den Cache.
"""

import logging
from datetime import date, datetime, timedelta
from typing import TypedDict

from django.conf import settings
from django.core.paginator import Page, Paginator
from django.db import transaction
from django.db.models import Min, QuerySet
from django.utils import timezone

from api.domain.caching import cached, invalidate
from api.domain.errors import NotFound
from api.models.news import NewsEntry

logger = logging.getLogger(__name__)

# So viele Eintraege gibt es hoechstens auf einmal.
PAGE_SIZE: int = 20

# Der Cache-Bereich der veroeffentlichten Eintraege.
NEWS_AREA: str = "news"


class NewsEntryDocument(TypedDict):
    """Ein Eintrag, wie ihn die API liefert, fuer Admins und Leser gleich."""

    id: int
    title: str
    text: str
    published_at: datetime


class NewsPageDocument(TypedDict):
    """Eine Seite der Eintraege, wie sie die API liefert; page ist die tatsaechlich gelieferte."""

    news: list[NewsEntryDocument]
    count: int
    page: int
    page_size: int


def entry_document(entry: NewsEntry) -> NewsEntryDocument:
    """Wandelt einen Eintrag in das Dokument der API um.

    Args:
        entry: Der gespeicherte Eintrag.

    Returns:
        Id, Titel, Text und Veroeffentlichungsdatum. Wann der Eintrag geschrieben
        wurde, geht Leser nichts an und fehlt deshalb.
    """
    return {"id": entry.id, "title": entry.title, "text": entry.text, "published_at": entry.published_at}


def published_page(number: str | None) -> Page[NewsEntry]:
    """Laedt eine Seite der veroeffentlichten Eintraege, der neueste zuerst.

    Args:
        number: Die gewuenschte Seite ab 1, ungeprueft. Ungueltige Werte ergeben
            Seite 1, zu grosse die letzte.

    Returns:
        Die gelieferte Seite mit hoechstens PAGE_SIZE Eintraegen; leer, wenn es keine gibt.
        Geplante Eintraege fehlen, auch in der Gesamtzahl.
    """
    return _page(NewsEntry.objects.filter(published_at__lte=timezone.now()), number)


def published_document(number: str | None) -> NewsPageDocument:
    """Liefert eine Seite der veroeffentlichten Eintraege fuer die API, die erste aus dem Cache.

    Args:
        number: Die gewuenschte Seite, wie bei published_page.

    Returns:
        Das Dokument der Seite. Ein geplanter Eintrag erscheint auch hier puenktlich.
    """
    # Nur die erste Seite: Die Zahl ist ungeprueft und kommt von jedem, mit
    # erfundenen Seiten liesse sich der Cache sonst von aussen fuellen.
    if number not in (None, "1"):
        return page_document(published_page(number))
    return cached(NEWS_AREA, "first", lambda: page_document(published_page(None)), _seconds_until_outdated)


def all_page(number: str | None) -> Page[NewsEntry]:
    """Laedt eine Seite aller Eintraege, auch der geplanten; nur fuer Admins.

    Args:
        number: Die gewuenschte Seite, wie bei published_page.

    Returns:
        Die gelieferte Seite wie bei published_page; geplante Eintraege stehen zuerst.
    """
    return _page(NewsEntry.objects.all(), number)


def page_document(page: Page[NewsEntry]) -> NewsPageDocument:
    """Wandelt eine Seite in das Dokument der API um.

    Args:
        page: Eine Seite aus published_page oder all_page.

    Returns:
        Die Eintraege, die Zahl aller Eintraege, die gelieferte Seite und die Seitengroesse.
    """
    return {
        "news": [entry_document(entry) for entry in page.object_list],
        "count": page.paginator.count,
        "page": page.number,
        "page_size": PAGE_SIZE,
    }


def create_entry(title: str, text: str, published_at: datetime) -> NewsEntry:
    """Legt einen Eintrag an.

    Args:
        title: Der Titel; Laenge und Leere prueft der Serializer.
        text: Der Text, reiner Text ohne Auszeichnung; geprueft wie der Titel.
        published_at: Ab wann Leser den Eintrag sehen; darf in der Zukunft oder
            Vergangenheit liegen.

    Returns:
        Der gespeicherte Eintrag.
    """
    entry: NewsEntry = NewsEntry.objects.create(title=title, text=text, published_at=published_at)
    invalidate(NEWS_AREA)
    logger.info("News-Eintrag %d angelegt.", entry.id)
    return entry


def update_entry(entry_id: int, title: str, text: str, published_at: datetime) -> NewsEntry:
    """Ersetzt Titel, Text und Veroeffentlichungsdatum; der Zeitpunkt des Erstellens bleibt.

    Args:
        entry_id: Id des Eintrags.
        title: Der neue Titel, geprueft wie bei create_entry.
        text: Der neue Text, geprueft wie bei create_entry.
        published_at: Das neue Veroeffentlichungsdatum. Liegt es in der Zukunft,
            verschwindet auch ein schon veroeffentlichter Eintrag bis dahin.

    Returns:
        Der geaenderte Eintrag.

    Raises:
        NotFound: Es gibt keinen Eintrag mit dieser Id.
    """
    with transaction.atomic():
        # Gesperrt, damit ein gleichzeitiges Loeschen NotFound ergibt und save()
        # den Eintrag nicht neu anlegt.
        entry: NewsEntry | None = NewsEntry.objects.select_for_update().filter(id=entry_id).first()
        if entry is None:
            raise _not_found()
        entry.title = title
        entry.text = text
        entry.published_at = published_at
        entry.save()
        invalidate(NEWS_AREA)
    logger.info("News-Eintrag %d geaendert.", entry_id)
    return entry


def delete_entry(entry_id: int) -> None:
    """Loescht einen Eintrag.

    Args:
        entry_id: Id des Eintrags.

    Raises:
        NotFound: Es gibt keinen Eintrag mit dieser Id.
    """
    deleted: int
    deleted, _ = NewsEntry.objects.filter(id=entry_id).delete()
    if not deleted:
        raise _not_found()
    invalidate(NEWS_AREA)
    logger.info("News-Eintrag %d geloescht.", entry_id)


def _page(entries: QuerySet[NewsEntry], number: str | None) -> Page[NewsEntry]:
    return Paginator(entries.order_by("-published_at", "-id"), PAGE_SIZE).get_page(number)


def _seconds_until_outdated() -> float:
    now: datetime = timezone.now()
    reset: datetime = _next_reset(now)
    upcoming: QuerySet[NewsEntry] = NewsEntry.objects.filter(published_at__gt=now)
    planned: datetime | None = upcoming.aggregate(first=Min("published_at"))["first"]
    return (min(planned or reset, reset) - now).total_seconds()


def _next_reset(now: datetime) -> datetime:
    today: date = now.astimezone(settings.CACHE_TIME_ZONE).date()
    reset: datetime = _reset_on(today)
    return reset if reset > now else _reset_on(today + timedelta(days=1))


def _reset_on(day: date) -> datetime:
    # Aus Tag und Uhrzeit neu gebildet statt 24 Stunden addiert: Der Tag der
    # Zeitumstellung hat 23 oder 25.
    return datetime.combine(day, settings.CACHE_NEWS_RESET_TIME, tzinfo=settings.CACHE_TIME_ZONE)


def _not_found() -> NotFound:
    return NotFound("Diesen News-Eintrag gibt es nicht.")
