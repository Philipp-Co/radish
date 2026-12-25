"""
Die Tabelle der Datenschutzseite. Sie verweist auf keine andere. Von aussen wird
ueber dieses Paket importiert: from api.datenschutz.models import Datenschutz.
"""

from api.datenschutz.models.datenschutz import Datenschutz

__all__ = ["Datenschutz"]
