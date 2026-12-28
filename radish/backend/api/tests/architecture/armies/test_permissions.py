from api.interfaces.armies.roles.has_army_admin_role import HasArmyAdminRole
from api.tests.architecture.permission_helpers import PermissionTestCase


class ArmiesPermissionTests(PermissionTestCase):
    """Die Rechte der Views, die den Armeekatalog pflegen."""

    def test_armies_verlangt_admin_armee(self) -> None:
        """Jede View liegt unter armies/admin/ und verlangt "Admin-Armee"; "Radish-Admin" genuegt nicht (ADR 8)."""
        self.assert_areas("armies", {"api/armies/admin/": HasArmyAdminRole})
