"""
Die News fuer den Adminbereich unter admin/news/: lesen, anlegen, ganz ersetzen
und loeschen. Nur mit der Rolle "Radish-Admin" (HasAdminRole). Anders als die
oeffentliche Liste (public_views.py) enthaelt die hier auch geplante Eintraege.
"""

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from api.interfaces.admin.roles.has_admin_role import HasAdminRole
from api.domain.news import entries
from api.interfaces.news.serializers.news_entry_serializer import NewsEntrySerializer
from api.models.news import NewsEntry


class AdminNewsListView(APIView):
    """Liefert eine Seite aller Eintraege (entries.all_page, "?page=" ab 1) oder legt einen an (create_entry)."""

    permission_classes = [IsAuthenticated, HasAdminRole]

    def get(self, request: Request) -> Response:
        return Response(entries.page_document(entries.all_page(request.query_params.get("page"))))

    def post(self, request: Request) -> Response:
        serializer: NewsEntrySerializer = NewsEntrySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        entry: NewsEntry = entries.create_entry(**serializer.validated_data)
        return Response(entries.entry_document(entry), status=status.HTTP_201_CREATED)


class AdminNewsDetailView(APIView):
    """Ersetzt Titel, Text und Datum eines Eintrags (entries.update_entry) oder loescht ihn (delete_entry)."""

    permission_classes = [IsAuthenticated, HasAdminRole]

    def put(self, request: Request, entry_id: int) -> Response:
        serializer: NewsEntrySerializer = NewsEntrySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        entry: NewsEntry = entries.update_entry(entry_id, **serializer.validated_data)
        return Response(entries.entry_document(entry))

    def delete(self, request: Request, entry_id: int) -> Response:
        entries.delete_entry(entry_id)
        return Response(status=status.HTTP_204_NO_CONTENT)
