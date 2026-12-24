"""
Die Beitraege von "Radish sucht" fuer den Adminbereich unter admin/wanted/:
anlegen, ganz ersetzen und loeschen. Nur mit der Rolle "Radish-Admin"
(HasAdminRole). Gelesen werden sie auch von Admins ueber die oeffentliche Liste
(ADR 4), deshalb gibt es hier kein GET.
"""

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from api.domain.wanted import posts
from api.interfaces.admin.roles.has_admin_role import HasAdminRole
from api.interfaces.admin.serializers.admin_wanted_post_serializer import AdminWantedPostSerializer
from api.models.wanted import WantedPost


class AdminWantedPostListView(APIView):
    """Legt einen Beitrag an (wanted.posts.create_post) und liefert ihn."""

    permission_classes = [IsAuthenticated, HasAdminRole]

    def post(self, request: Request) -> Response:
        serializer: AdminWantedPostSerializer = AdminWantedPostSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        post: WantedPost = posts.create_post(**serializer.validated_data)
        return Response(posts.post_document(post), status=status.HTTP_201_CREATED)


class AdminWantedPostDetailView(APIView):
    """Ersetzt Titel und Text eines Beitrags (wanted.posts.update_post) oder loescht ihn (delete_post)."""

    permission_classes = [IsAuthenticated, HasAdminRole]

    def put(self, request: Request, post_id: int) -> Response:
        serializer: AdminWantedPostSerializer = AdminWantedPostSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        post: WantedPost = posts.update_post(post_id, **serializer.validated_data)
        return Response(posts.post_document(post))

    def delete(self, request: Request, post_id: int) -> Response:
        posts.delete_post(post_id)
        return Response(status=status.HTTP_204_NO_CONTENT)
