"""
Die Tabelle der Notifications. Sie verweist auf keine andere, und nur
api/domain/notifications/notifications.py greift darauf zu.
"""

from api.models.notifications.notification import Notification

__all__ = ["Notification"]
