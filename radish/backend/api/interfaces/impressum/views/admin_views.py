from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from api.domain.impressum import details
from api.interfaces.impressum.serializers.impressum_serializer import ImpressumSerializer
from api.interfaces.admin.roles.has_admin_role import HasAdminRole


class AdminImpressumView(APIView):
    """Aendert das Impressum, nur die genannten Felder (details.update)."""

    permission_classes = [IsAuthenticated, HasAdminRole]

    def patch(self, request: Request) -> Response:
        serializer: ImpressumSerializer = ImpressumSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        return Response(details.update(serializer.validated_data))
