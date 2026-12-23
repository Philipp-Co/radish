from django.db import models

from api.models.social.user import User


class FriendRequest(models.Model):
    """Eine offene Freundschaftsanfrage; mit der Bestaetigung wird aus ihr die Freundschaft (Relationship)."""

    # CASCADE: ohne einen der beiden User ist die Anfrage sinnlos.
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name="+")
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name="+")

    class Meta:
        db_table = "social_friend_request"
        constraints = [
            models.UniqueConstraint(fields=["sender", "recipient"], name="unique_friend_request_per_direction"),
            models.CheckConstraint(
                condition=~models.Q(sender=models.F("recipient")), name="friend_request_not_to_oneself"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.sender_id} -> {self.recipient_id}"
