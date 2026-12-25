from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from api.datenschutz.domain import details


class DatenschutzView(APIView):
    """Liefert die Werte der Datenschutzseite (details.current_document), auch ohne Anmeldung (ADR 4)."""

    # Ohne Token-Pruefung: sonst bekaeme ein Leser mit abgelaufenem Token 401.
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, _request: Request) -> Response:
        return Response(details.current_document())
