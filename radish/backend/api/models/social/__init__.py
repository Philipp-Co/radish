"""
Die Tabellen des Freundesystems. Sie verweisen nur untereinander, nie auf
Player oder Game (ADR 3). Von aussen wird ueber dieses Paket importiert:
from api.models.social import Relationship. Wie in api.models gehoert ein neues
Model in die Liste, damit Django es laedt.
"""

from api.models.social.chat_message import ChatMessage
from api.models.social.friend_request import FriendRequest
from api.models.social.game_invitation import GameInvitation
from api.models.social.relationship import Relationship
from api.models.social.user import User

__all__ = ["ChatMessage", "FriendRequest", "GameInvitation", "Relationship", "User"]
