from django.db import models

from api.models.social.user import User

# So viele Zeichen darf eine Nachricht hoechstens haben.
CHAT_TEXT_MAX_LENGTH: int = 128


class ChatMessage(models.Model):
    """Eine Chatnachricht zwischen zwei Usern. Die Id waechst mit jeder Nachricht, nach ihr wird sortiert."""

    # CASCADE: ohne einen der beiden User ist die Nachricht sinnlos.
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name="+")
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)
    text = models.CharField(max_length=CHAT_TEXT_MAX_LENGTH)

    class Meta:
        db_table = "social_chat_message"
        constraints = [
            models.CheckConstraint(
                condition=~models.Q(sender=models.F("recipient")), name="chat_message_not_to_oneself"
            ),
        ]
        indexes = [models.Index(fields=["sender", "recipient"], name="chat_message_by_pair")]

    # Ohne den Text: __str__ landet leicht im Log.
    def __str__(self) -> str:
        return f"{self.sender_id} -> {self.recipient_id} ({self.pk})"
