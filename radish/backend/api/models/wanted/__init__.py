"""
Die Tabelle von "Radish sucht". Sie verweist auf keine andere. Von aussen wird
ueber dieses Paket importiert: from api.models.wanted import WantedPost.
"""

from api.models.wanted.wanted_post import WantedPost

__all__ = ["WantedPost"]
