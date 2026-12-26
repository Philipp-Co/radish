from api.interfaces.player.roles.has_player_role import HasPlayerRole
from api.tests.architecture.permission_helpers import PermissionTestCase


class SocialPermissionTests(PermissionTestCase):
    """Die Rechte der Views des Freundesystems."""

    def test_social_verlangt_die_rolle(self) -> None:
        """Jede View verlangt die Rolle "Player"."""
        self.assert_areas("social", {"api/client/": HasPlayerRole})
