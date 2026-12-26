"""
Die Verwaltung des Forums unter forum/admin/: Topics pflegen, Threads schliessen,
oeffnen und verschieben, fremde Beitraege loeschen. Nur mit der Rolle "Admin-Forum"
(HasForumAdminRole, ADR 8). Lesen und selbst schreiben geht auch fuer Forum-Admins
ueber die uebrigen Endpunkte des Forums.
"""

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from api.domain.forum import posts, threads, topics
from api.interfaces.forum.request_author import request_author
from api.interfaces.forum.roles.has_forum_admin_role import HasForumAdminRole
from api.interfaces.forum.serializers.thread_closed_serializer import ThreadClosedSerializer
from api.interfaces.forum.serializers.thread_topic_serializer import ThreadTopicSerializer
from api.interfaces.forum.serializers.topic_serializer import TopicSerializer


class AdminTopicListView(APIView):
    """Legt ein Topic an (topics.create_topic)."""

    permission_classes = [IsAuthenticated, HasForumAdminRole]

    def post(self, request: Request) -> Response:
        serializer: TopicSerializer = TopicSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(topics.create_topic(**serializer.validated_data), status=status.HTTP_201_CREATED)


class AdminTopicView(APIView):
    """Ersetzt Name und Beschreibung eines Topics (topics.update_topic) oder loescht es samt Threads (delete_topic)."""

    permission_classes = [IsAuthenticated, HasForumAdminRole]

    def put(self, request: Request, topic_id: int) -> Response:
        serializer: TopicSerializer = TopicSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(topics.update_topic(topic_id, **serializer.validated_data))

    def delete(self, request: Request, topic_id: int) -> Response:
        topics.delete_topic(topic_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class AdminThreadView(APIView):
    """Loescht einen beliebigen Thread samt Posts (threads.delete_thread)."""

    permission_classes = [IsAuthenticated, HasForumAdminRole]

    def delete(self, request: Request, thread_id: int) -> Response:
        threads.delete_thread(thread_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class AdminThreadClosedView(APIView):
    """Schliesst einen Thread oder oeffnet ihn wieder (threads.set_thread_closed)."""

    permission_classes = [IsAuthenticated, HasForumAdminRole]

    def put(self, request: Request, thread_id: int) -> Response:
        serializer: ThreadClosedSerializer = ThreadClosedSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(
            threads.set_thread_closed(thread_id, request_author(request).id, **serializer.validated_data)
        )


class AdminThreadTopicView(APIView):
    """Verschiebt einen Thread in ein anderes Topic (threads.move_thread)."""

    permission_classes = [IsAuthenticated, HasForumAdminRole]

    def put(self, request: Request, thread_id: int) -> Response:
        serializer: ThreadTopicSerializer = ThreadTopicSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(threads.move_thread(thread_id, request_author(request).id, **serializer.validated_data))


class AdminPostView(APIView):
    """Loescht einen beliebigen Post (posts.delete_post)."""

    permission_classes = [IsAuthenticated, HasForumAdminRole]

    def delete(self, request: Request, post_id: int) -> Response:
        posts.delete_post(post_id)
        return Response(status=status.HTTP_204_NO_CONTENT)
