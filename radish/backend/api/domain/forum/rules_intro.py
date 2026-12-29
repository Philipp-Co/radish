"""
Der freie Text oben auf der Regelseite des Forums: Forum-Admins aendern ihn, lesen kann
ihn jeder Benutzer des Forums. Wer was darf, prueft die Interface-Schicht.
"""

import logging
from typing import TypedDict

from django.conf import settings

from api.domain.caching import cached, invalidate
from api.domain.forum.numbered_entries import RULES_AREA
from api.models.forum import RulesIntro

logger = logging.getLogger(__name__)

# Es gibt nur eine Regelseite, die Zeile ihres Texts hat immer diese Id.
RULES_INTRO_ID: int = 1


class RulesIntroDocument(TypedDict):
    """Der Text, wie ihn die API liefert; leer, solange keiner gespeichert ist."""

    content: str


def current_intro() -> RulesIntroDocument:
    """Liest den Text, aus dem Cache, wenn er dort steht.

    Returns:
        Der gespeicherte Text; vor dem ersten Speichern ist er leer.
    """
    return cached(RULES_AREA, "intro", _stored_intro, lambda: settings.CACHE_FORUM_RULES_SECONDS)


def update_intro(content: str) -> RulesIntroDocument:
    """Ersetzt den Text.

    Args:
        content: Der neue Text, reiner Text; die Laenge prueft der Serializer. Leer
            nimmt er den bisherigen zurueck.

    Returns:
        Der Text nach dem Speichern.
    """
    intro: RulesIntro
    intro, _ = RulesIntro.objects.update_or_create(id=RULES_INTRO_ID, defaults={"content": content})
    invalidate(RULES_AREA)
    logger.info("Text der Regelseite geaendert.")
    return _document(intro)


def _stored_intro() -> RulesIntroDocument:
    return _document(RulesIntro.objects.filter(id=RULES_INTRO_ID).first() or RulesIntro())


def _document(intro: RulesIntro) -> RulesIntroDocument:
    return {"content": intro.content}
