from rest_framework.permissions import AllowAny

from api.interfaces.admin.roles.has_admin_role import HasAdminRole
from api.tests.architecture.permission_helpers import PermissionTestCase


class DatenschutzPermissionTests(PermissionTestCase):
    """Die Rechte der Views der Datenschutzseite."""

    def test_datenschutz_verlangt_die_rolle_zum_schreiben(self) -> None:
        """Lesen darf jeder ohne Anmeldung (ADR 4), aendern nur "Radish-Admin"."""
        self.assert_areas("datenschutz", {"api/admin/": HasAdminRole, "api/public/": AllowAny})
