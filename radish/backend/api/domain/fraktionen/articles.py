"""
Die Artikel der Fraktionen: Texte zu einer Fraktion und zu ihren Einheiten, Waffen und
Gegenstaenden; ihre Bilder stehen in article_images.py. Das Modul kennt den
Armeekatalog nicht. Zusammengefuehrt wird beides in der Interface-Schicht, ueber die Namen.
Wer was darf, prueft ebenfalls die Interface-Schicht.
"""

import logging
from typing import TypedDict
from uuid import UUID

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import QuerySet

from api.domain.caching import cached, invalidate
from api.domain.errors import Conflict, Invalid, NotFound
from api.models.fraktionen import Article, ArticleKind
from api.models.fraktionen.article import ENTRY_TEXT_MAX_LENGTH, FACTION_TEXT_MAX_LENGTH

logger = logging.getLogger(__name__)

# Der Cache-Bereich der Artikel, auch fuer die Ids ihrer Bilder (article_images.py).
ARTICLES_AREA: str = "fraktionen.articles"


class ArticleDocument(TypedDict):
    """Ein Artikel, wie ihn die API liefert; image_id ist None ohne Bild."""

    id: int
    kind: str
    faction: str
    name: str
    text: str
    image_id: UUID | None


def all_articles() -> list[ArticleDocument]:
    """Laedt alle Artikel, auch solche, zu denen der Armeekatalog nichts enthaelt.

    Returns:
        Die Artikel ohne ihre Bilder, sortiert nach Fraktion, Art und Name.
    """
    return [_document(article) for article in _without_images().order_by("faction", "kind", "name")]


def articles_of(faction: str) -> list[ArticleDocument]:
    """Laedt alle Artikel einer Fraktion mit einer Abfrage oder aus dem Cache.

    Args:
        faction: Der Name der Fraktion, genau wie eingetragen. Es muss sie geben, das prueft
            der Aufrufer: Auch ein leeres Ergebnis belegt einen Platz im Cache.

    Returns:
        Ihr eigener Artikel und die ihres Arsenals, ohne die Bilder; leer, wenn es keine gibt.
    """
    return cached(
        ARTICLES_AREA,
        f"faction:{faction}",
        lambda: [_document(article) for article in _without_images().filter(faction=faction)],
        lambda: settings.CACHE_FACTIONS_SECONDS,
    )


def banner_ids() -> dict[str, UUID | None]:
    """Je Fraktion mit einem Artikel die Id ihres Banners, None ohne Banner; aus dem Cache, wenn es dort steht."""
    return cached(ARTICLES_AREA, "banners", _stored_banner_ids, lambda: settings.CACHE_FACTIONS_SECONDS)


def article(article_id: int) -> ArticleDocument:
    """Laedt einen Artikel.

    Args:
        article_id: Id des Artikels.

    Returns:
        Der Artikel ohne sein Bild.

    Raises:
        NotFound: Es gibt keinen Artikel mit dieser Id.
    """
    found: Article | None = _without_images().filter(pk=article_id).first()
    if found is None:
        raise article_not_found()
    return _document(found)


def create_article(kind: str, faction: str, name: str, text: str) -> ArticleDocument:
    """Legt einen Artikel ohne Bild an.

    Args:
        kind: Wovon er handelt, ein Wert aus ArticleKind; das prueft der Serializer.
        faction: Name der Fraktion. Ob der Armeekatalog ihn kennt, prueft niemand.
        name: Name der Einheit, der Waffe oder des Gegenstands; leer bei der Fraktion selbst.
        text: Reiner Text, darf leer sein.

    Returns:
        Der gespeicherte Artikel.

    Raises:
        Invalid: Der Name fehlt oder ist zu viel (Feld "name"), oder der Text ist zu lang
            fuer diese Art (Feld "text").
        Conflict: Dazu gibt es schon einen Artikel (Feld "name", bei der Fraktion "faction").
    """
    created: Article = Article(kind=kind, faction=faction, name=name, text=text)
    _save(created)
    invalidate(ARTICLES_AREA)
    logger.info("Artikel %d (%s) angelegt.", created.pk, kind)
    return _document(created)


def update_article(article_id: int, kind: str, faction: str, name: str, text: str) -> ArticleDocument:
    """Ersetzt alles ausser dem Bild.

    Args:
        article_id: Id des Artikels.
        kind: Die neue Art, geprueft wie bei create_article.
        faction: Der neue Name der Fraktion.
        name: Der neue Name, geprueft wie bei create_article.
        text: Der neue Text, geprueft wie bei create_article.

    Returns:
        Der geaenderte Artikel.

    Raises:
        NotFound: Es gibt keinen Artikel mit dieser Id.
        Invalid: Name oder Text passt nicht, wie bei create_article.
        Conflict: Dazu gibt es schon einen anderen Artikel, wie bei create_article.
    """
    with transaction.atomic():
        # Gesperrt: save() meldete einen gleichzeitig geloeschten Artikel sonst als Fehler.
        changed: Article | None = _without_images().select_for_update(no_key=True).filter(pk=article_id).first()
        if changed is None:
            raise article_not_found()
        changed.kind = kind
        changed.faction = faction
        changed.name = name
        changed.text = text
        # Nur diese Felder: Ein Bild, das inzwischen hochgeladen wurde, bleibt.
        _save(changed, ["kind", "faction", "name", "text"])
        invalidate(ARTICLES_AREA)
    logger.info("Artikel %d (%s) geaendert.", article_id, kind)
    return _document(changed)


def delete_article(article_id: int) -> None:
    """Loescht einen Artikel samt seinem Bild, endgueltig.

    Args:
        article_id: Id des Artikels.

    Raises:
        NotFound: Es gibt keinen Artikel mit dieser Id.
    """
    deleted: int
    deleted, _ = Article.objects.filter(pk=article_id).delete()
    if not deleted:
        raise article_not_found()
    invalidate(ARTICLES_AREA)
    logger.info("Artikel %d geloescht.", article_id)


def article_not_found() -> NotFound:
    """Der Fehler fuer eine unbekannte Id."""
    return NotFound("Diesen Artikel gibt es nicht.")


def _stored_banner_ids() -> dict[str, UUID | None]:
    return dict(Article.objects.filter(kind=ArticleKind.FACTION).values_list("faction", "image_id"))


def _without_images() -> QuerySet[Article]:
    # Ein Bild hat bis zu 25 MB; geladen wird es nur zum Ausliefern.
    return Article.objects.defer("image")


def _document(entry: Article) -> ArticleDocument:
    return {
        "id": entry.pk,
        "kind": entry.kind,
        "faction": entry.faction,
        "name": entry.name,
        "text": entry.text,
        "image_id": entry.image_id,
    }


def _save(entry: Article, update_fields: list[str] | None = None) -> None:
    _check_name(entry)
    _check_text(entry)
    try:
        # Eigener Savepoint: nach dem Fehler bleibt die umgebende Transaktion benutzbar.
        with transaction.atomic():
            entry.save(update_fields=update_fields)
    except IntegrityError as error:
        raise _conflict(entry) from error


def _check_name(entry: Article) -> None:
    is_faction: bool = entry.kind == ArticleKind.FACTION
    if is_faction and entry.name:
        raise Invalid("Der Artikel einer Fraktion hat keinen eigenen Namen.", "name")
    if not is_faction and not entry.name:
        raise Invalid("Der Name fehlt.", "name")


def _check_text(entry: Article) -> None:
    longest: int = FACTION_TEXT_MAX_LENGTH if entry.kind == ArticleKind.FACTION else ENTRY_TEXT_MAX_LENGTH
    if len(entry.text) > longest:
        raise Invalid(f"Höchstens {longest} Zeichen.", "text")


def _conflict(entry: Article) -> Conflict:
    if entry.kind == ArticleKind.FACTION:
        return Conflict("Zu dieser Fraktion gibt es schon einen Artikel.", "faction")
    return Conflict("Zu diesem Namen gibt es in der Fraktion schon einen Artikel.", "name")
