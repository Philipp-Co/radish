"""
Die Tabelle der Lizenzen. Sie verweist auf keine andere. Von aussen wird ueber
dieses Paket importiert: from api.models.lizenzen import License.
"""

from api.models.lizenzen.license import License

__all__ = ["License"]
