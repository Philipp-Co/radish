"""
Der freie Text oben auf der Regelseite des Forums: Forum-Admins aendern ihn, lesen kann
ihn jeder Benutzer des Forums. Wer was darf, prueft die Interface-Schicht.
"""

import logging
from typing import TypedDict

from api.models.forum import RulesIntro

logger = logging.getLogger(__name__)

# Es gibt nur eine Regelseite, die Zeile ihres Texts hat immer diese Id.
RULES_INTRO_ID: int = 1


class RulesIntroDocument(TypedDict):
    """Der Text, wie ihn die API liefert; leer, solange keiner gespeichert ist."""

    content: str


def current_intro() -> RulesIntroDocument:
    """Liest den Text.

    Returns:
        Der gespeicherte Text; vor dem ersten Speichern ist er leer.
    """
    return _document(RulesIntro.objects.filter(id=RULES_INTRO_ID).first() or RulesIntro())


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
    logger.info("Text der Regelseite geaendert.")
    return _document(intro)


def _document(intro: RulesIntro) -> RulesIntroDocument:
    return {"content": intro.content}
