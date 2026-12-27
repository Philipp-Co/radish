from django.db import models

# So viele Zeichen darf der Text hoechstens haben.
RULES_INTRO_MAX_LENGTH: int = 4096


class RulesIntro(models.Model):
    """Der freie Text oben auf der Regelseite. Es gibt hoechstens eine Zeile (domain/forum/rules_intro.py)."""

    content = models.CharField(max_length=RULES_INTRO_MAX_LENGTH, blank=True, default="")

    class Meta:
        db_table = "forum_rules_intro"

    # Ohne den Text: __str__ landet leicht im Log.
    def __str__(self) -> str:
        return str(self.pk)
