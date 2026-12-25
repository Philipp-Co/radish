"""
WebSocket-URL-Konfiguration -- das Pendant zu api/urls.py, nur fuer Channels
statt fuer normale Django-Views (siehe config/asgi.py, wo das eingehaengt
wird).
"""

# Nur fuer Type Hints: Djangos Standard-User-Model (kein AUTH_USER_MODEL).
# pylint: disable-next=imported-auth-user
from django.contrib.auth.models import User
from django.urls import re_path

from api.domain.players import player_for_user
from api.interfaces.player.views import consumers
from api.interfaces.notifications.views.consumers import NotificationConsumer


def _player_id(user: User) -> int:
    # "" laesst den gespeicherten Namen stehen.
    return player_for_user(user, "").id


websocket_urlpatterns = [
    re_path(r"^ws/echo/$", consumers.EchoConsumer.as_asgi()),
    # Das Modul kennt keine Player, deshalb bekommt es die Zuordnung hier.
    re_path(r"^ws/notifications/$", NotificationConsumer.as_asgi(receiver_id_of=_player_id)),
]
