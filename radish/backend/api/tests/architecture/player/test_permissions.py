from api.interfaces.player.roles.has_player_role import HasPlayerRole
from api.tests.architecture.permission_helpers import PermissionTestCase


class PlayerPermissionTests(PermissionTestCase):
    """Die Rechte der Views des Spielerbereichs."""

    def test_player_verlangt_die_rolle(self) -> None:
        """Jede View verlangt die Rolle "Player"."""
        self.assert_areas("player", {"api/client/": HasPlayerRole})
