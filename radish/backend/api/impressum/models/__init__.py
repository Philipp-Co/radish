"""
Die Tabelle des Impressums. Sie verweist auf keine andere. Von aussen wird ueber
dieses Paket importiert: from api.impressum.models import Impressum.
"""

from api.impressum.models.impressum import Impressum

__all__ = ["Impressum"]
