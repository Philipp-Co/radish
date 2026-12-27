"""
Die Tabellen des Forums. Sie verweisen nur untereinander, nie auf Player. Von
aussen wird ueber dieses Paket importiert: from api.models.forum import Topic.
Wie in api.models gehoert ein neues Model in die Liste, damit Django es laedt.
"""

from api.models.forum.attachment import Attachment
from api.models.forum.author import Author
from api.models.forum.consequence import Consequence
from api.models.forum.numbered_entry import NumberedEntry
from api.models.forum.post import Post
from api.models.forum.rule import Rule
from api.models.forum.rules_intro import RulesIntro
from api.models.forum.thread import Thread
from api.models.forum.topic import Topic

__all__ = ["Attachment", "Author", "Consequence", "NumberedEntry", "Post", "Rule", "RulesIntro", "Thread", "Topic"]
