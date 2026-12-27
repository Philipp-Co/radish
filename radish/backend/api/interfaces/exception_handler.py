"""
Der Exception-Handler von DRF fuer das ganze Backend (REST_FRAMEWORK
["EXCEPTION_HANDLER"] in config/settings.py): macht aus einem fachlichen Fehler
der domain-Schicht (api/domain/errors.py) eine Antwort, alles andere reicht er
an den Handler von DRF weiter.

Format: {"detail": "<meldung>"}, oder {"<feld>": ["<meldung>"]}, wenn der Fehler
an einem Eingabefeld haengt -- wie die Validierungsfehler der Serializer.
"""

from typing import Any

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler, set_rollback

from api.domain.errors import Busy, Conflict, DomainError, Forbidden, Invalid, NotFound, ServiceFailed

# Status je Fehlerart. Eine Unterklasse erbt den Status ihrer Basis.
STATUS_BY_ERROR: dict[type[DomainError], int] = {
    Invalid: status.HTTP_400_BAD_REQUEST,
    Forbidden: status.HTTP_403_FORBIDDEN,
    NotFound: status.HTTP_404_NOT_FOUND,
    Conflict: status.HTTP_409_CONFLICT,
    ServiceFailed: status.HTTP_502_BAD_GATEWAY,
    Busy: status.HTTP_503_SERVICE_UNAVAILABLE,
}


def status_for(error: DomainError) -> int:
    """Der Status zur Fehlerart; eine Art ohne Eintrag ist ein Programmierfehler (500)."""
    kind: type
    for kind in type(error).__mro__:
        if kind in STATUS_BY_ERROR:
            return STATUS_BY_ERROR[kind]
    return status.HTTP_500_INTERNAL_SERVER_ERROR


# Any: Signatur von DRFs exception_handler (context ist ein freies dict).
def domain_exception_handler(exc: Exception, context: dict[str, Any]) -> Response | None:
    if not isinstance(exc, DomainError):
        return exception_handler(exc, context)
    # Wie DRF bei seinen eigenen Fehlern: eine Anfrage-Transaktion
    # (ATOMIC_REQUESTS) nicht bestaetigen.
    set_rollback()
    body: dict[str, object] = {exc.field: [exc.message]} if exc.field else {"detail": exc.message}
    return Response(body, status=status_for(exc))
