from uuid import UUID

from django.http import HttpResponse
from django.utils.cache import get_conditional_response
from django.utils.http import quote_etag
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.views import APIView

from api.domain.fraktionen import article_images
from api.interfaces.fraktionen.roles.has_fraktionen_role import HasFraktionenRole


class ImageView(APIView):
    """
    Ein Banner oder das Bild zu einem Eintrag des Arsenals (article_images.article_image).
    Mit Rolle, also nicht per <img src>, sondern ueber den Client mit Token.
    """

    permission_classes = [IsAuthenticated, HasFraktionenRole]

    def get(self, request: Request, image_id: UUID) -> HttpResponse:
        article_images.check_image_exists(image_id)
        # Ein neues Bild bekommt eine neue Id, sie genuegt als ETag. Kennt der
        # Browser es schon, bleibt es in der Datenbank (304).
        etag: str = quote_etag(str(image_id))
        response: HttpResponse = get_conditional_response(request, etag) or _png_response(image_id)
        response["ETag"] = etag
        response["Cache-Control"] = "private, no-cache"
        return response


def _png_response(image_id: UUID) -> HttpResponse:
    response: HttpResponse = HttpResponse(article_images.article_image(image_id), content_type="image/png")
    response["Content-Disposition"] = f'inline; filename="{image_id}.png"'
    return response
