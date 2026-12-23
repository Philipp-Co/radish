from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from api.domain.social import chat
from api.interfaces.admin.roles.has_admin_role import HasAdminRole


class AdminChatView(APIView):
    """
    Loescht alle Chatnachrichten aller Spieler (social.chat.delete_all_messages).
    Lesen kann ein Admin sie hier bewusst nicht.
    """

    permission_classes = [IsAuthenticated, HasAdminRole]

    def delete(self, request: Request) -> Response:
        chat.delete_all_messages()
        return Response(status=status.HTTP_204_NO_CONTENT)
