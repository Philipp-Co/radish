from rest_framework.permissions import BasePermission

from api.interfaces.forum.roles.has_forum_admin_role import HasForumAdminRole
from api.interfaces.forum.roles.has_forum_role import HasForumRole
from api.tests.architecture.permission_helpers import PermissionTestCase

AREAS: dict[str, type[BasePermission]] = {"api/forum/": HasForumRole, "api/forum/admin/": HasForumAdminRole}


class ForumPermissionTests(PermissionTestCase):
    """Die Rechte der Views des Forums."""

    def test_forum_verlangt_player_oder_admin_forum(self) -> None:
        """Jede View verlangt "Player" oder "Admin-Forum", unter forum/admin/ nur "Admin-Forum" (ADR 8)."""
        self.assert_areas("forum", AREAS)
