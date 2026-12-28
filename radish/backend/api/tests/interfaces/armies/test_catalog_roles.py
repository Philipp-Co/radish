from rest_framework import status
from rest_framework.test import APIClient

from api.models import Species, Weapon
from api.tests.army_test_case import ArmyTestCase
from api.tests.helpers import (
    ADMIN_TOKEN,
    ARMY_ADMIN_TOKEN,
    FORUM_ADMIN_TOKEN,
    PLAYER_TOKEN,
    TestToken,
    authenticate,
)

CATALOG: str = "/api/armies/admin/catalog/"


class CatalogRoleTests(ArmyTestCase):
    """Den Armeekatalog pflegt nur, wer "Admin-Armee" hat, und nur ueber das Frontend (ADR 2, ADR 8)."""

    def _client(self, token: TestToken) -> APIClient:
        client: APIClient = APIClient()
        authenticate(client, self.user, token)
        return client

    def _answers(self, client: APIClient) -> set[int]:
        entries: dict[str, int] = {
            "species": self.humans.id,
            "unit-types": self.squad.id,
            "profiles": self.leader.id,
            "weapons": self.rifle.id,
            "equipment": self.medkit.id,
        }
        answers: set[int] = set()
        kind: str
        entry_id: int
        for kind, entry_id in entries.items():
            url: str = f"{CATALOG}{kind}/"
            answers |= {
                client.get(url).status_code,
                client.post(url, {"name": "Orks"}, format="json").status_code,
                client.get(f"{url}{entry_id}/").status_code,
                client.patch(f"{url}{entry_id}/", {"name": "Orks"}, format="json").status_code,
                client.get(f"{url}{entry_id}/removal-impact/").status_code,
                client.delete(f"{url}{entry_id}/").status_code,
            }
        return answers

    def test_ohne_die_rolle_ist_alles_verboten(self) -> None:
        other_client: TestToken = {"azp": "radish-game-server", "realm_access": {"roles": ["Admin-Armee"]}}

        self.assertEqual(self._answers(APIClient()), {status.HTTP_401_UNAUTHORIZED})
        name: str
        token: TestToken
        for name, token in (
            ("Radish-Admin", ADMIN_TOKEN),
            ("Admin-Forum", FORUM_ADMIN_TOKEN),
            ("Player", PLAYER_TOKEN),
            ("fremder Client", other_client),
        ):
            with self.subTest(name):
                self.assertEqual(self._answers(self._client(token)), {status.HTTP_403_FORBIDDEN})

        self.assertFalse(Species.objects.filter(name="Orks").exists())
        self.assertTrue(Weapon.objects.filter(pk=self.rifle.pk, name="Gewehr").exists())

    def test_admin_armee_pflegt_nur_den_katalog(self) -> None:
        client: APIClient = self._client(ARMY_ADMIN_TOKEN)

        self.assertEqual(client.get(f"{CATALOG}weapons/").status_code, status.HTTP_200_OK)
        url: str
        for url in ("/api/admin/servers/", "/api/admin/sprites/", "/api/forum/topics/", "/api/client/armies/"):
            self.assertEqual(client.get(url).status_code, status.HTTP_403_FORBIDDEN, url)
        self.assertEqual(client.get("/api/admin/catalog/weapons/").status_code, status.HTTP_404_NOT_FOUND)
