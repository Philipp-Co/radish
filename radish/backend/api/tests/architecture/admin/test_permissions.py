from api.interfaces.admin.roles.has_admin_role import HasAdminRole
from api.tests.architecture.permission_helpers import PermissionTestCase


class AdminPermissionTests(PermissionTestCase):
    """Die Rechte der Views des Adminbereichs, auch von "Radish sucht"."""

    def test_admin_verlangt_die_rolle(self) -> None:
        """Jede View verlangt die Rolle "Radish-Admin"."""
        self.assert_areas("admin", {"api/admin/": HasAdminRole})
