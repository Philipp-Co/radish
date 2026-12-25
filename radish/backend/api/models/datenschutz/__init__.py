"""
Die Tabelle der Datenschutzseite. Sie verweist auf keine andere. Von aussen wird
ueber dieses Paket importiert: from api.models.datenschutz import Datenschutz.
"""

from api.models.datenschutz.datenschutz import Datenschutz

__all__ = ["Datenschutz"]
