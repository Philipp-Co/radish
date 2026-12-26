"""Die Topics fuer Benutzer des Forums, nur lesend; gepflegt werden sie unter forum/admin/."""

from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from api.domain.forum import topics
from api.interfaces.forum.roles.has_forum_role import HasForumRole


class TopicListView(APIView):
    """Alle Topics, nach Namen (topics.all_topics)."""

    permission_classes = [IsAuthenticated, HasForumRole]

    def get(self, request: Request) -> Response:
        return Response({"topics": topics.all_topics()})


class TopicView(APIView):
    """Ein Topic (topics.topic_document); seine Threads liefert ThreadListView."""

    permission_classes = [IsAuthenticated, HasForumRole]

    def get(self, request: Request, topic_id: int) -> Response:
        return Response(topics.topic_document(topic_id))
