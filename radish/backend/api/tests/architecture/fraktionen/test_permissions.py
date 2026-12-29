from rest_framework.permissions import BasePermission

from api.interfaces.fraktionen.roles.has_fluff_admin_role import HasFluffAdminRole
from api.interfaces.fraktionen.roles.has_fraktionen_role import HasFraktionenRole
from api.tests.architecture.permission_helpers import PermissionTestCase

AREAS: dict[str, type[BasePermission]] = {
    "api/fraktionen/": HasFraktionenRole,
    "api/fraktionen/admin/": HasFluffAdminRole,
}


class FraktionenPermissionTests(PermissionTestCase):
    """Die Rechte der Views der Fraktionen."""

    def test_fraktionen_verlangt_player_oder_admin_fluff(self) -> None:
        """Jede View verlangt "Player" oder "Admin-Fluff", unter fraktionen/admin/ nur "Admin-Fluff" (ADR 8)."""
        self.assert_areas("fraktionen", AREAS)
