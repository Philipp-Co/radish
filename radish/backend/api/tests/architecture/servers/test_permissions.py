from api.interfaces.servers.roles.has_server_role import HasServerRole
from api.tests.architecture.permission_helpers import PermissionTestCase


class ServersPermissionTests(PermissionTestCase):
    """Die Rechte der Views fuer die Spielinstanzen."""

    def test_servers_verlangt_die_rolle(self) -> None:
        """Jede View verlangt die Rolle "Technischer-User-Server"."""
        self.assert_areas("servers", {"api/servers/": HasServerRole})
