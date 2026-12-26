"""
Die Tabellen des Forums. Sie verweisen nur untereinander, nie auf Player. Von
aussen wird ueber dieses Paket importiert: from api.models.forum import Topic.
Wie in api.models gehoert ein neues Model in die Liste, damit Django es laedt.
"""

from api.models.forum.author import Author
from api.models.forum.post import Post
from api.models.forum.thread import Thread
from api.models.forum.topic import Topic

__all__ = ["Author", "Post", "Thread", "Topic"]
