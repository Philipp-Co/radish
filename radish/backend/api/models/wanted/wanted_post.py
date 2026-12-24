from django.db import models

# So viele Zeichen duerfen Titel und Text eines Beitrags hoechstens haben.
WANTED_TITLE_MAX_LENGTH: int = 128
WANTED_TEXT_MAX_LENGTH: int = 1024


class WantedPost(models.Model):
    """Ein Beitrag unter "Radish sucht". Die Id waechst mit jedem Beitrag, nach ihr wird sortiert."""

    title = models.CharField(max_length=WANTED_TITLE_MAX_LENGTH)
    text = models.CharField(max_length=WANTED_TEXT_MAX_LENGTH)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "wanted_post"

    def __str__(self) -> str:
        return self.title
