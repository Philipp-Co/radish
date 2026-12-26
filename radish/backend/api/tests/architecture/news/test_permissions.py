from rest_framework.permissions import AllowAny

from api.interfaces.admin.roles.has_admin_role import HasAdminRole
from api.tests.architecture.permission_helpers import PermissionTestCase


class NewsPermissionTests(PermissionTestCase):
    """Die Rechte der Views der News."""

    def test_news_verlangt_die_rolle_zum_schreiben(self) -> None:
        """Lesen darf jeder ohne Anmeldung (ADR 4), aendern nur "Radish-Admin"."""
        self.assert_areas("news", {"api/admin/": HasAdminRole, "api/public/": AllowAny})
