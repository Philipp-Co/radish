"""
Die Tabelle des Impressums. Sie verweist auf keine andere. Von aussen wird ueber
dieses Paket importiert: from api.models.impressum import Impressum.
"""

from api.models.impressum.impressum import Impressum

__all__ = ["Impressum"]
