"""
Fachliche Fehler der domain-Schicht. Sie kennen kein HTTP: die Art des Fehlers
steckt in der Klasse, die Meldung ist fuer den Spieler bzw. Admin bestimmt und
geht so an den Client. Welcher Status daraus wird, entscheidet allein
api/interfaces/exception_handler.py.

Wird ein DomainError in einer Transaktion geworfen, rollt sie zurueck -- anders
als eine fruehe Fehler-Response, die sie bestaetigt haette.
"""


class DomainError(Exception):
    """
    Basis aller fachlichen Fehler. field nennt das Eingabefeld, an dem der
    Fehler haengt (etwa "name"), sonst betrifft er die Anfrage als Ganzes.
    """

    def __init__(self, message: str, field: str | None = None) -> None:
        super().__init__(message)
        self.message: str = message
        self.field: str | None = field


class Invalid(DomainError):
    """Die Eingabe passt nicht zu den Regeln (z.B. Armee zu teuer)."""


class Forbidden(DomainError):
    """Der Nutzer darf das nicht (z.B. nur der Host startet)."""


class NotFound(DomainError):
    """Das Gesuchte gibt es nicht -- oder nicht fuer diesen Nutzer."""


class Conflict(DomainError):
    """Der Zustand laesst es gerade nicht zu (z.B. schon in einem Spiel)."""


class ServiceFailed(DomainError):
    """Ein anderer Dienst (z.B. die Spielinstanz) hat den Auftrag nicht ausgefuehrt."""


class Busy(DomainError):
    """Dafuer ist gerade kein Platz frei; derselbe Versuch kann gleich danach gelingen."""
