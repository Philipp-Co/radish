from django.db import models


class Notification(models.Model):
    """Ein Hinweis, der auf seine Zustellung wartet; zugestellte und abgelaufene werden geloescht."""

    # Anzeigetext des Absenders, keine Id: das Modul koennte sie nicht aufloesen.
    sender = models.TextField()
    # Fasst eine Player.id, bewusst ohne Fremdschluessel: das Modul kennt kein
    # anderes Subsystem.
    receiver = models.BigIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    valid_until = models.DateTimeField()
    payload = models.TextField()

    class Meta:
        db_table = "notifications_notification"
        indexes = [
            models.Index(fields=["receiver", "id"], name="notification_receiver_idx"),
            models.Index(fields=["valid_until"], name="notification_valid_until_idx"),
        ]

    def __str__(self) -> str:
        return str(self.pk)
