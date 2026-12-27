"""
Die Verwaltung des Forums unter forum/admin/: Topics und die Regelseite pflegen, Threads
schliessen, oeffnen und verschieben, fremde Beitraege loeschen. Nur mit der Rolle "Admin-Forum"
(HasForumAdminRole, ADR 8). Lesen und selbst schreiben geht auch fuer Forum-Admins
ueber die uebrigen Endpunkte des Forums.
"""

from typing import ClassVar

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from api.domain.forum import numbered_entries, posts, rules_intro, threads, topics
from api.interfaces.forum.request_author import request_author
from api.interfaces.forum.roles.has_forum_admin_role import HasForumAdminRole
from api.interfaces.forum.serializers.numbered_entry_serializer import NumberedEntrySerializer
from api.interfaces.forum.serializers.rules_intro_serializer import RulesIntroSerializer
from api.interfaces.forum.serializers.thread_closed_serializer import ThreadClosedSerializer
from api.interfaces.forum.serializers.thread_topic_serializer import ThreadTopicSerializer
from api.interfaces.forum.serializers.topic_serializer import TopicSerializer
from api.models.forum import Consequence, NumberedEntry, Rule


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


class AdminEntryListView(APIView):
    """Legt einen Eintrag einer nummerierten Liste an (numbered_entries.create_entry); welcher, sagt die Unterklasse."""

    permission_classes = [IsAuthenticated, HasForumAdminRole]
    model: ClassVar[type[NumberedEntry]]

    def post(self, request: Request) -> Response:
        serializer: NumberedEntrySerializer = NumberedEntrySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(
            numbered_entries.create_entry(self.model, **serializer.validated_data), status=status.HTTP_201_CREATED
        )


class AdminEntryView(APIView):
    """
    Ersetzt Nummer, Name und Beschreibung eines Eintrags (numbered_entries.update_entry) oder loescht ihn
    (delete_entry); aus welcher Liste, sagt die Unterklasse.
    """

    permission_classes = [IsAuthenticated, HasForumAdminRole]
    model: ClassVar[type[NumberedEntry]]

    def put(self, request: Request, entry_id: int) -> Response:
        serializer: NumberedEntrySerializer = NumberedEntrySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(numbered_entries.update_entry(self.model, entry_id, **serializer.validated_data))

    def delete(self, request: Request, entry_id: int) -> Response:
        numbered_entries.delete_entry(self.model, entry_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class AdminRuleListView(AdminEntryListView):
    """Legt eine Regel an."""

    model = Rule


class AdminRuleView(AdminEntryView):
    """Aendert oder loescht eine Regel."""

    model = Rule


class AdminConsequenceListView(AdminEntryListView):
    """Legt eine Konsequenz an."""

    model = Consequence


class AdminConsequenceView(AdminEntryView):
    """Aendert oder loescht eine Konsequenz."""

    model = Consequence


class AdminRulesIntroView(APIView):
    """Ersetzt den Text oben auf der Regelseite (rules_intro.update_intro)."""

    permission_classes = [IsAuthenticated, HasForumAdminRole]

    def put(self, request: Request) -> Response:
        serializer: RulesIntroSerializer = RulesIntroSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(rules_intro.update_intro(**serializer.validated_data))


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
