"""
Die Tabelle der News. Sie verweist auf keine andere. Von aussen wird ueber
dieses Paket importiert: from api.news.models import NewsEntry.
"""

from api.news.models.news_entry import NewsEntry

__all__ = ["NewsEntry"]
