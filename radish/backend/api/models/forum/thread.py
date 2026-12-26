from django.db import models

from api.models.forum.author import Author
from api.models.forum.topic import Topic

# So viele Zeichen duerfen die Texte eines Threads hoechstens haben.
THREAD_TITLE_MAX_LENGTH: int = 128
THREAD_DESCRIPTION_MAX_LENGTH: int = 512
THREAD_CONTENT_MAX_LENGTH: int = 8192


class Thread(models.Model):
    """Ein Thread in einem Topic. Ist er geschlossen, kommen keine Posts mehr dazu."""

    # CASCADE: mit dem Topic verschwinden seine Threads. Ohne eigenen Index, den
    # deckt thread_by_topic mit ab.
    topic = models.ForeignKey(Topic, on_delete=models.CASCADE, related_name="threads", db_index=False)
    # PROTECT: sonst rissen die Threads eines geloeschten Autors fremde Posts mit weg.
    author = models.ForeignKey(Author, on_delete=models.PROTECT, related_name="+")
    title = models.CharField(max_length=THREAD_TITLE_MAX_LENGTH)
    description = models.CharField(max_length=THREAD_DESCRIPTION_MAX_LENGTH)
    content = models.CharField(max_length=THREAD_CONTENT_MAX_LENGTH)
    is_closed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    # Leer, bis der Autor den Text aendert; Schliessen zaehlt nicht.
    updated_at = models.DateTimeField(null=True)

    class Meta:
        db_table = "forum_thread"
        indexes = [models.Index(fields=["topic", "is_closed", "-id"], name="thread_by_topic")]

    # Ohne den Titel: __str__ landet leicht im Log.
    def __str__(self) -> str:
        return str(self.pk)
