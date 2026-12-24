from django.db import models


class User(models.Model):
    """
    Ein User des Freundesystems. Die Id vergibt nicht diese Tabelle: sie traegt
    denselben Wert wie Player.id, bewusst ohne Fremdschluessel (ADR 3).
    """

    id = models.BigIntegerField(primary_key=True)

    class Meta:
        db_table = "social_user"

    def __str__(self) -> str:
        return str(self.pk)
