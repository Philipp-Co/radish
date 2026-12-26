"""
Die Threads fuer Benutzer des Forums. Aendern und loeschen kann hier nur der Autor,
solange der Thread offen ist; schliessen und fremde Threads loeschen Forum-Admins unter forum/admin/.
"""

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from api.domain.forum import threads
from api.domain.forum.authors import AuthorIdentity
from api.interfaces.forum.request_author import request_author
from api.interfaces.forum.roles.has_forum_role import HasForumRole
from api.interfaces.forum.serializers.thread_serializer import ThreadSerializer


class ThreadListView(APIView):
    """
    Die Threads eines Topics. GET: eine Seite der offenen, mit "?closed=1" der
    geschlossenen, die Seite kommt als "?page=" ab 1 (threads.threads_page). POST:
    einen Thread anlegen (threads.create_thread).
    """

    permission_classes = [IsAuthenticated, HasForumRole]

    def get(self, request: Request, topic_id: int) -> Response:
        reader: AuthorIdentity = request_author(request)
        closed: bool = request.query_params.get("closed") == "1"
        return Response(threads.threads_page(topic_id, reader.id, closed, request.query_params.get("page")))

    def post(self, request: Request, topic_id: int) -> Response:
        serializer: ThreadSerializer = ThreadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        thread: threads.ThreadDocument = threads.create_thread(
            topic_id, request_author(request), **serializer.validated_data
        )
        return Response(thread, status=status.HTTP_201_CREATED)


class NewestThreadsView(APIView):
    """Die neuesten offenen Threads aus allen Topics, fuer den Hub (threads.newest_threads)."""

    permission_classes = [IsAuthenticated, HasForumRole]

    def get(self, request: Request) -> Response:
        return Response(threads.newest_threads(request_author(request).id))


class ThreadView(APIView):
    """
    Ein Thread ohne seine Posts (threads.thread_document). Der Autor ersetzt seine
    Texte (update_own_thread) oder loescht ihn (delete_own_thread).
    """

    permission_classes = [IsAuthenticated, HasForumRole]

    def get(self, request: Request, thread_id: int) -> Response:
        return Response(threads.thread_document(thread_id, request_author(request).id))

    def put(self, request: Request, thread_id: int) -> Response:
        serializer: ThreadSerializer = ThreadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(
            threads.update_own_thread(thread_id, request_author(request).id, **serializer.validated_data)
        )

    def delete(self, request: Request, thread_id: int) -> Response:
        threads.delete_own_thread(thread_id, request_author(request).id)
        return Response(status=status.HTTP_204_NO_CONTENT)
