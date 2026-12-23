from django.db import models

from api.models.social.user import User


class GameInvitation(models.Model):
    """
    "sender" hat "recipient" in seine Lobby eingeladen. Die Einladung gilt nur
    fuer diese eine Lobby: verschwindet das Spiel, oeffnet sie kein spaeteres.
    """

    # CASCADE: ohne einen der beiden User ist die Einladung sinnlos.
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name="+")
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name="+")

    # Dieselbe Id wie das Spiel (Game.id), bewusst ohne Fremdschluessel (ADR 3).
    lobby_id = models.BigIntegerField()

    class Meta:
        db_table = "social_game_invitation"
        constraints = [
            models.UniqueConstraint(fields=["sender", "recipient"], name="unique_game_invitation_per_direction"),
            models.CheckConstraint(
                condition=~models.Q(sender=models.F("recipient")), name="game_invitation_not_to_oneself"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.sender_id} -> {self.recipient_id}"
