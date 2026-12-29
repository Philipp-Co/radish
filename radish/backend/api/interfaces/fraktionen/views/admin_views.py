"""
Die Pflege der Fraktionen unter fraktionen/admin/: Texte und Bilder zu Fraktionen, Einheiten,
Waffen und Gegenstaenden. Nur mit der Rolle "Admin-Fluff" (HasFluffAdminRole, ADR 8). Eine
Ratenbegrenzung gibt es bewusst nicht; wie viele Bilder zugleich neu kodiert werden,
begrenzt api/domain/images.py.
"""

from rest_framework import status
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from api.domain.fraktionen import article_images, articles
from api.interfaces.fraktionen.roles.has_fluff_admin_role import HasFluffAdminRole
from api.interfaces.fraktionen.serializers.article_image_serializer import ArticleImageSerializer
from api.interfaces.fraktionen.serializers.article_serializer import ArticleSerializer


class AdminArticleListView(APIView):
    """Listet alle Artikel (articles.all_articles), POST legt einen an (create_article)."""

    permission_classes = [IsAuthenticated, HasFluffAdminRole]

    def get(self, request: Request) -> Response:
        return Response({"articles": articles.all_articles()})

    def post(self, request: Request) -> Response:
        serializer: ArticleSerializer = ArticleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(articles.create_article(**serializer.validated_data), status=status.HTTP_201_CREATED)


class AdminArticleView(APIView):
    """Ersetzt einen Artikel ohne sein Bild (articles.update_article) oder loescht ihn samt Bild (delete_article)."""

    permission_classes = [IsAuthenticated, HasFluffAdminRole]

    def put(self, request: Request, article_id: int) -> Response:
        serializer: ArticleSerializer = ArticleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(articles.update_article(article_id, **serializer.validated_data))

    def delete(self, request: Request, article_id: int) -> Response:
        articles.delete_article(article_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class AdminArticleImageView(APIView):
    """
    Setzt das Bild eines Artikels, bei einer Fraktion ihr Banner (multipart: "file",
    article_images.set_image), oder entfernt es (remove_image).
    """

    permission_classes = [IsAuthenticated, HasFluffAdminRole]
    parser_classes = [MultiPartParser]

    def put(self, request: Request, article_id: int) -> Response:
        serializer: ArticleImageSerializer = ArticleImageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(article_images.set_image(article_id, serializer.validated_data["file"]))

    def delete(self, request: Request, article_id: int) -> Response:
        article_images.remove_image(article_id)
        return Response(status=status.HTTP_204_NO_CONTENT)
