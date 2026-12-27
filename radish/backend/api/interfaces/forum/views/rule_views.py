"""
Die Regelseite fuer Benutzer des Forums, nur lesend: Text, Regeln und Konsequenzen.
Gepflegt wird sie unter forum/admin/.
"""

from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from api.domain.forum import numbered_entries, rules_intro
from api.interfaces.forum.roles.has_forum_role import HasForumRole
from api.models.forum import Consequence, Rule


class RuleListView(APIView):
    """Alle Regeln, nach ihrer Nummer (numbered_entries.all_entries)."""

    permission_classes = [IsAuthenticated, HasForumRole]

    def get(self, request: Request) -> Response:
        return Response({"rules": numbered_entries.all_entries(Rule)})


class ConsequenceListView(APIView):
    """Alle Konsequenzen, nach ihrer Nummer (numbered_entries.all_entries)."""

    permission_classes = [IsAuthenticated, HasForumRole]

    def get(self, request: Request) -> Response:
        return Response({"consequences": numbered_entries.all_entries(Consequence)})


class RulesIntroView(APIView):
    """Der Text oben auf der Regelseite (rules_intro.current_intro)."""

    permission_classes = [IsAuthenticated, HasForumRole]

    def get(self, request: Request) -> Response:
        return Response(rules_intro.current_intro())
