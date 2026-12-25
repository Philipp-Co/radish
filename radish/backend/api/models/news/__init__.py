"""
Die Tabelle der News. Sie verweist auf keine andere. Von aussen wird ueber
dieses Paket importiert: from api.models.news import NewsEntry.
"""

from api.models.news.news_entry import NewsEntry

__all__ = ["NewsEntry"]
