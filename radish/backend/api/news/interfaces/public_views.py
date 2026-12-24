from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from api.news.domain import entries


class NewsListView(APIView):
    """
    Eine Seite der veroeffentlichten News, der neueste Eintrag zuerst
    (entries.published_page); geplante sieht nur ein Admin (admin_views.py). Die
    Seite kommt als "?page=" (ab 1); page in der Antwort ist die tatsaechlich
    gelieferte, count die Zahl aller veroeffentlichten Eintraege. Lesen darf jeder, auch ohne
    Anmeldung (ADR 4); gepflegt werden die News im Adminbereich (admin_views.py).
    """

    # Ohne Token-Pruefung: sonst bekaeme ein Leser mit abgelaufenem Token 401.
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request: Request) -> Response:
        return Response(entries.page_document(entries.published_page(request.query_params.get("page"))))
