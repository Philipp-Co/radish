"""
Die Tabelle der Fraktionen. Sie verweist auf keine andere, auch nicht auf den
Armeekatalog. Von aussen wird ueber dieses Paket importiert:
from api.models.fraktionen import Article.
"""

from api.models.fraktionen.article import Article, ArticleKind

__all__ = ["Article", "ArticleKind"]
