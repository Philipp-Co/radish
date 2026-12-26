from rest_framework.permissions import AllowAny

from api.tests.architecture.permission_helpers import PermissionTestCase


class PublicPermissionTests(PermissionTestCase):
    """Die Rechte der Views des oeffentlichen Lesebereichs."""

    def test_public_liest_nur_und_ohne_anmeldung(self) -> None:
        """Der oeffentliche Lesebereich (ADR 4), hier mit den Views von "Radish sucht"."""
        self.assert_areas("public", {"api/public/": AllowAny})
