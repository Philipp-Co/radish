import uuid

from django.db import models

from api.models.forum.post import Post

# So gross darf eine hochgeladene PNG hoechstens sein, in Byte.
ATTACHMENT_BYTES_MAX: int = 5 * 1024 * 1024
# So viele Pixel darf sie je Seite hoechstens haben.
ATTACHMENT_PIXELS_MAX: int = 4096
# So viele Anhaenge darf ein Post hoechstens haben.
ATTACHMENTS_PER_POST_MAX: int = 5


class Attachment(models.Model):
    """
    Ein Bild unter einem Post, immer als PNG und immer neu kodiert, nie die
    hochgeladenen Bytes selbst. Die Id ist zugleich der Dateiname; den
    urspruenglichen kennt die Datenbank nicht.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    # CASCADE: ohne den Post ist der Anhang sinnlos. Ohne eigenen Index, den
    # deckt attachment_by_post mit ab.
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="attachments", db_index=False)
    data = models.BinaryField()
    # Die Id ist zufaellig, nach ihr laesst sich nicht sortieren.
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "forum_attachment"
        indexes = [models.Index(fields=["post", "created_at"], name="attachment_by_post")]

    def __str__(self) -> str:
        return str(self.pk)
