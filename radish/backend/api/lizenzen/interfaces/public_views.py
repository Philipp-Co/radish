from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from api.lizenzen.domain import licenses


class LicenseListView(APIView):
    """Liefert alle Lizenzen (licenses.all_documents), auch ohne Anmeldung (ADR 4)."""

    # Ohne Token-Pruefung: sonst bekaeme ein Leser mit abgelaufenem Token 401.
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, _request: Request) -> Response:
        return Response(licenses.all_documents())
