"""
Die Tabelle der Lizenzen. Sie verweist auf keine andere. Von aussen wird ueber
dieses Paket importiert: from api.lizenzen.models import License.
"""

from api.lizenzen.models.license import License

__all__ = ["License"]
