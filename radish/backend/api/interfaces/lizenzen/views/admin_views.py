from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from api.interfaces.admin.roles.has_admin_role import HasAdminRole
from api.domain.lizenzen import licenses
from api.interfaces.lizenzen.serializers.license_serializer import LicenseSerializer


class AdminLicenseListView(APIView):
    """Fuegt eine Lizenz hinzu (licenses.add_license)."""

    permission_classes = [IsAuthenticated, HasAdminRole]

    def post(self, request: Request) -> Response:
        serializer: LicenseSerializer = LicenseSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(licenses.add_license(**serializer.validated_data), status=status.HTTP_201_CREATED)


class AdminLicenseDetailView(APIView):
    """Entfernt eine Lizenz (licenses.remove_license)."""

    permission_classes = [IsAuthenticated, HasAdminRole]

    def delete(self, _request: Request, license_id: int) -> Response:
        licenses.remove_license(license_id)
        return Response(status=status.HTTP_204_NO_CONTENT)
