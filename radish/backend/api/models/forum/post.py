from django.db import models

from api.models.forum.author import Author
from api.models.forum.thread import Thread

# So viele Zeichen darf ein Post hoechstens haben.
POST_CONTENT_MAX_LENGTH: int = 4096


class Post(models.Model):
    """Eine Antwort in einem Thread. Die Id waechst mit jedem Post, nach ihr wird sortiert."""

    # CASCADE: ohne den Thread ist der Post sinnlos. Ohne eigenen Index, den
    # deckt post_by_thread mit ab.
    thread = models.ForeignKey(Thread, on_delete=models.CASCADE, related_name="posts", db_index=False)
    # PROTECT: ein Post verschwindet nur, wenn ihn jemand loescht.
    author = models.ForeignKey(Author, on_delete=models.PROTECT, related_name="+")
    content = models.CharField(max_length=POST_CONTENT_MAX_LENGTH)
    created_at = models.DateTimeField(auto_now_add=True)
    # Leer, bis der Autor den Text aendert.
    updated_at = models.DateTimeField(null=True)

    class Meta:
        db_table = "forum_post"
        indexes = [models.Index(fields=["thread", "id"], name="post_by_thread")]

    # Ohne den Text: __str__ landet leicht im Log.
    def __str__(self) -> str:
        return str(self.pk)
