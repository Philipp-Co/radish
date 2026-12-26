"""Die Posts fuer Benutzer des Forums; fremde loeschen Forum-Admins unter forum/admin/."""

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from api.domain.forum import posts
from api.interfaces.forum.request_author import request_author
from api.interfaces.forum.roles.has_forum_role import HasForumRole
from api.interfaces.forum.serializers.post_serializer import PostSerializer


class PostListView(APIView):
    """
    Die Posts eines Threads. GET: eine Seite, der aelteste zuerst, als "?page=" ab 1
    (posts.posts_page). POST: einen Post schreiben (posts.create_post).
    """

    permission_classes = [IsAuthenticated, HasForumRole]

    def get(self, request: Request, thread_id: int) -> Response:
        return Response(posts.posts_page(thread_id, request_author(request).id, request.query_params.get("page")))

    def post(self, request: Request, thread_id: int) -> Response:
        serializer: PostSerializer = PostSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        post: posts.PostDocument = posts.create_post(thread_id, request_author(request), **serializer.validated_data)
        return Response(post, status=status.HTTP_201_CREATED)


class PostView(APIView):
    """
    Ersetzt den Text eines eigenen Posts (posts.update_own_post) oder loescht ihn
    (delete_own_post), beides nur, solange der Thread offen ist.
    """

    permission_classes = [IsAuthenticated, HasForumRole]

    def put(self, request: Request, post_id: int) -> Response:
        serializer: PostSerializer = PostSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(posts.update_own_post(post_id, request_author(request).id, **serializer.validated_data))

    def delete(self, request: Request, post_id: int) -> Response:
        posts.delete_own_post(post_id, request_author(request).id)
        return Response(status=status.HTTP_204_NO_CONTENT)
