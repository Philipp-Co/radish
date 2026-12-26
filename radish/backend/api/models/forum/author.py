from django.db import models

# So lang wie Player.name: jeder Benutzername passt hinein.
AUTHOR_NAME_MAX_LENGTH: int = 255


class Author(models.Model):
    """
    Wer im Forum schreibt. Die Id vergibt nicht diese Tabelle: sie traegt
    denselben Wert wie Player.id, bewusst ohne Fremdschluessel, weil das Forum
    kein anderes Subsystem kennt.
    """

    id = models.BigIntegerField(primary_key=True)
    name = models.CharField(max_length=AUTHOR_NAME_MAX_LENGTH)

    class Meta:
        db_table = "forum_author"

    # Ohne den Namen: __str__ landet leicht im Log.
    def __str__(self) -> str:
        return str(self.pk)
