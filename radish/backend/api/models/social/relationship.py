from django.db import models

from api.models.social.user import User


class Relationship(models.Model):
    """
    Wie "user" zu "other" steht, je Blickrichtung eine Zeile:
    - mit ignores: "user" ignoriert "other"; das gilt unabhaengig von der Gegenzeile.
    - ohne ignores: die beiden sind Freunde; es gibt dann immer beide Zeilen.
    """

    # CASCADE: ohne einen der beiden User ist die Beziehung sinnlos.
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="+")
    other = models.ForeignKey(User, on_delete=models.CASCADE, related_name="+")
    ignores = models.BooleanField(default=False)

    class Meta:
        db_table = "social_relationship"
        constraints = [
            models.UniqueConstraint(fields=["user", "other"], name="unique_relationship_per_direction"),
            models.CheckConstraint(condition=~models.Q(user=models.F("other")), name="relationship_not_with_oneself"),
        ]

    def __str__(self) -> str:
        return f"{self.user_id} {'ignoriert' if self.ignores else 'ist Freund von'} {self.other_id}"
