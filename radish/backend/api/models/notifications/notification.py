from django.db import models


class Notification(models.Model):
    """
    Ein Hinweis, der auf seine Zustellung wartet, je Empfaenger und Absender
    hoechstens einer; zugestellte und abgelaufene werden geloescht.
    """

    # Das verschickende Subsystem, z.B. "social.chat", nie ein Spieler (ADR 7).
    sender = models.TextField()
    # Fasst eine Player.id, bewusst ohne Fremdschluessel: das Modul kennt kein
    # anderes Subsystem.
    receiver = models.BigIntegerField()
    valid_until = models.DateTimeField()
    # JSON nach schema/notification-payload.schema.json.
    payload = models.TextField()

    class Meta:
        db_table = "notifications_notification"
        constraints = [
            models.UniqueConstraint(fields=["receiver", "sender"], name="notification_unique_sender"),
        ]
        indexes = [
            models.Index(fields=["valid_until"], name="notification_valid_until_idx"),
        ]

    def __str__(self) -> str:
        return str(self.pk)
