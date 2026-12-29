"""
Selten geaenderte Dokumente zwischenspeichern, mit Djangos Cache-Framework (ADR 12).
Nur diese Datei benutzt unter api/ den Cache. Wo er liegt und wie lange was gilt,
steht in config/cache_config.py.

Ein gemeinsamer Baustein ohne Fachlichkeit: auch unabhaengige Subsysteme duerfen ihn
benutzen, er selbst kennt keines. Jeder Bereich gehoert einem Subsystem und beginnt
mit dessen Namen, z.B. "forum.rules".

Zu jedem Bereich steht im Cache eine Generation, ein zufaelliger Wert, der Teil
jedes Schluessels ist. Verworfen wird, indem sie wechselt. Leeren allein genuegte
nicht: Wer den alten Stand gelesen hat, bevor ein anderer speichert und leert,
legte ihn danach wieder ab, und dort bliebe er bis zum Ablauf.
"""

import logging
from collections.abc import Callable
from hashlib import sha256
from uuid import uuid4

from django.core.cache import BaseCache, caches
from django.db import transaction

logger = logging.getLogger(__name__)

# None ist ein gueltiger Eintrag, deshalb ein eigenes Zeichen fuer "fehlt".
_MISSING: object = object()


def cached[T](area: str, key: str, load: Callable[[], T], seconds: Callable[[], float]) -> T:
    """Liefert ein Dokument aus dem Cache und laedt es nur, wenn es dort fehlt.

    Nicht in einer Transaktion aufrufen, die den Bereich schon geaendert hat: Der
    Cache hielte sonst einen Stand, den ein Rollback zuruecknimmt.

    Args:
        area: Der Bereich, der zusammen verworfen wird.
        key: Das Dokument darin. Nie ungeprueft aus einer Anfrage, sonst koennte jeder
            den Cache fuellen. Jeder Text ist erlaubt.
        load: Laedt das Dokument. Es muss fuer jeden Leser gleich sein und darf keine
            Models enthalten. Wirft load, wird nichts gespeichert.
        seconds: Wie lange es gilt, 0 speichert nicht. Wird nur gefragt, wenn
            geladen wird, und zwar davor.

    Returns:
        Das Dokument; aus dem Cache eine Kopie.
    """
    pages: BaseCache = caches["pages"]
    # Django bemaengelt Leerzeichen und lange Schluessel, und beides kommt in Namen vor.
    hashed_key: str = sha256(key.encode()).hexdigest()
    # Vor load gelesen: verwirft inzwischen jemand den Bereich, landet der alte
    # Stand unter einer Generation, die niemand mehr liest.
    full_key: str = f"{area}:{pages.get_or_set(area, _new_generation, None)}:{hashed_key}"
    # Any: der Cache kennt den Typ nicht; unter dem Schluessel liegt, was load geliefert hat.
    document: T = pages.get(full_key, _MISSING)
    if document is _MISSING:
        timeout: float = seconds()
        document = load()
        pages.set(full_key, document, timeout)
    return document


def invalidate(area: str) -> None:
    """Verwirft alle Dokumente eines Bereichs, sobald die Transaktion abgeschlossen ist.

    Ohne Transaktion sofort; nach einem Rollback bleibt der Cache, wie er ist.

    Args:
        area: Der Bereich, wie bei cached.
    """
    transaction.on_commit(lambda: _start_generation(area))


def _start_generation(area: str) -> None:
    caches["pages"].set(area, _new_generation(), None)
    logger.debug("Cache-Bereich %s verworfen.", area)


def _new_generation() -> str:
    return uuid4().hex
