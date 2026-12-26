from django.db import models

# So viele Zeichen duerfen Name und Beschreibung hoechstens haben.
TOPIC_NAME_MAX_LENGTH: int = 128
TOPIC_DESCRIPTION_MAX_LENGTH: int = 1024


class Topic(models.Model):
    """Ein Thema des Forums; darunter stehen die Threads."""

    name = models.CharField(max_length=TOPIC_NAME_MAX_LENGTH, unique=True)
    description = models.CharField(max_length=TOPIC_DESCRIPTION_MAX_LENGTH)

    class Meta:
        db_table = "forum_topic"

    def __str__(self) -> str:
        return self.name
