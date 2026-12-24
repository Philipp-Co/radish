from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from api.domain.wanted import posts


class WantedPostListView(APIView):
    """
    Alle Beitraege von "Radish sucht", der neueste zuerst, unter {"posts": [...]}
    (wanted.posts.all_posts). Lesen darf sie jeder, auch ohne Anmeldung (ADR 4);
    gepflegt werden sie im Adminbereich (admin/views/admin_wanted_views.py).
    """

    # Ohne Token-Pruefung: sonst bekaeme ein Leser mit abgelaufenem Token 401.
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request: Request) -> Response:
        return Response({"posts": [posts.post_document(post) for post in posts.all_posts()]})
