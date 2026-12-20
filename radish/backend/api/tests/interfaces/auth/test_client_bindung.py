from rest_framework import status
from rest_framework.test import APITestCase

from api.tests.helpers import RealmAccess, TestResponse, TestToken, User, authenticate

# Je Bereich ein Endpunkt, die verlangte Rolle und der Client, von dem das
# Token stammen muss (docs/adrs/adr_2_tokens-an-den-anfordernden-client-binden.md).
BEREICHE: list[tuple[str, str, str]] = [
    ("/api/client/maps/", "Player", "radish-web"),
    ("/api/admin/servers/", "Radish-Admin", "radish-web"),
    ("/api/servers/", "Technischer-User-Server", "radish-game-server"),
]

FREMDE_CLIENTS: list[str] = ["radish-web", "radish-game-server", "radish-backend"]


class ClientBindungTests(APITestCase):
    """
    Sichert ADR 2: Die Rolle allein reicht in keinem Bereich, das Token muss
    auch vom Client des Bereichs stammen. Bekommt ein Service-Account
    versehentlich eine Rolle, oeffnet sie ihm den Bereich trotzdem nicht.
    """

    def setUp(self) -> None:
        self.user = User.objects.create(username="konto")

    def _get(self, url: str, token: TestToken | dict[str, RealmAccess]) -> TestResponse:
        # Ein Token ohne "azp" passt nicht zu TestToken; das dict reicht der
        # Permission trotzdem, sie liest es nur mit .get.
        authenticate(self.client, self.user, token)  # type: ignore[arg-type]
        return self.client.get(url)

    def test_rolle_von_fremdem_client_wird_abgelehnt(self) -> None:
        url: str
        role: str
        client_id: str
        for url, role, client_id in BEREICHE:
            fremd: str
            for fremd in (other for other in FREMDE_CLIENTS if other != client_id):
                with self.subTest(url=url, azp=fremd):
                    token: TestToken = {"azp": fremd, "realm_access": {"roles": [role]}}
                    self.assertEqual(self._get(url, token).status_code, status.HTTP_403_FORBIDDEN)

    def test_rolle_ohne_client_wird_abgelehnt(self) -> None:
        url: str
        role: str
        for url, role, _ in BEREICHE:
            with self.subTest(url=url):
                token: dict[str, RealmAccess] = {"realm_access": {"roles": [role]}}
                self.assertEqual(self._get(url, token).status_code, status.HTTP_403_FORBIDDEN)

    def test_rolle_vom_richtigen_client_kommt_durch(self) -> None:
        url: str
        role: str
        client_id: str
        for url, role, client_id in BEREICHE:
            with self.subTest(url=url):
                token: TestToken = {"azp": client_id, "realm_access": {"roles": [role]}}
                self.assertEqual(self._get(url, token).status_code, status.HTTP_200_OK)
