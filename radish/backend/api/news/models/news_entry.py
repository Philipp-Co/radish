from django.db import models

# So viele Zeichen duerfen Titel und Text eines Eintrags hoechstens haben.
NEWS_TITLE_MAX_LENGTH: int = 128
NEWS_TEXT_MAX_LENGTH: int = 4096


class NewsEntry(models.Model):
    """Ein Eintrag der News; Leser sehen ihn erst ab published_at, danach wird auch sortiert."""

    title = models.CharField(max_length=NEWS_TITLE_MAX_LENGTH)
    text = models.CharField(max_length=NEWS_TEXT_MAX_LENGTH)
    created_at = models.DateTimeField(auto_now_add=True)
    published_at = models.DateTimeField()

    class Meta:
        db_table = "news_entry"

    def __str__(self) -> str:
        return self.title
