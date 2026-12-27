"""
Die Bilder unter den Posts. Hochladen und entfernen kann sie nur der Autor, solange der
Thread offen ist; Forum-Admins loeschen den ganzen Post unter forum/admin/.
"""

from typing import NoReturn
from uuid import UUID

from django.http import HttpRequest, HttpResponse
from django.utils.cache import get_conditional_response
from django.utils.http import quote_etag
from rest_framework import status
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from api.domain.forum import attachments
from api.interfaces.forum.request_author import request_author
from api.interfaces.forum.roles.has_forum_role import HasForumRole
from api.interfaces.forum.serializers.attachment_serializer import AttachmentSerializer
from api.interfaces.forum.throttles import UploadPerDayThrottle, UploadPerMinuteThrottle, too_many_uploads


class AttachmentListView(APIView):
    """
    Haengt ein Bild an einen eigenen Post (multipart: "file", attachments.add_own_attachment). Je
    Anfrage nur eines: das Neukodieren dauert, und daphne bricht nach 25 Sekunden ab.
    """

    permission_classes = [IsAuthenticated, HasForumRole]
    parser_classes = [MultiPartParser]
    throttle_classes = [UploadPerMinuteThrottle, UploadPerDayThrottle]

    def throttled(self, request: HttpRequest, wait: float | None) -> NoReturn:
        """Meldet eine erreichte Grenze auf Deutsch (too_many_uploads)."""
        raise too_many_uploads(wait)

    def post(self, request: Request, post_id: int) -> Response:
        serializer: AttachmentSerializer = AttachmentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        attachment: attachments.AttachmentDocument = attachments.add_own_attachment(
            post_id, request_author(request).id, serializer.validated_data["file"]
        )
        return Response(attachment, status=status.HTTP_201_CREATED)


class AttachmentView(APIView):
    """
    Das Bild eines Anhangs (attachments.attachment_image); der Autor entfernt es
    (delete_own_attachment). Mit Rolle, also nicht per <img src>, sondern ueber den Client mit Token.
    """

    permission_classes = [IsAuthenticated, HasForumRole]

    def get(self, request: Request, attachment_id: UUID) -> HttpResponse:
        attachments.check_attachment_exists(attachment_id)
        # Ein Anhang aendert sich nie, seine Id genuegt als ETag. Kennt der Browser
        # ihn schon, bleibt das Bild in der Datenbank (304).
        etag: str = quote_etag(str(attachment_id))
        response: HttpResponse = get_conditional_response(request, etag) or _png_response(attachment_id)
        response["ETag"] = etag
        response["Cache-Control"] = "private, no-cache"
        return response

    def delete(self, request: Request, attachment_id: UUID) -> Response:
        attachments.delete_own_attachment(attachment_id, request_author(request).id)
        return Response(status=status.HTTP_204_NO_CONTENT)


def _png_response(attachment_id: UUID) -> HttpResponse:
    response: HttpResponse = HttpResponse(attachments.attachment_image(attachment_id), content_type="image/png")
    response["Content-Disposition"] = f'inline; filename="{attachment_id}.png"'
    return response
