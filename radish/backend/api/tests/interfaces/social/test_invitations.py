from rest_framework import status
from rest_framework.test import APIClient

from api.models import Game, GameServer, Player
from api.models.social import GameInvitation
from api.tests.helpers import SERVER_TOKEN, TestResponse, User, authenticate
from api.tests.social_test_case import SocialTestCase

INVITATIONS: str = "/api/client/invitations/"


class InvitationTests(SocialTestCase):
    """Anna laedt Bert ein: die Lobby entsteht sofort, Bert betritt sie erst mit der Annahme."""

    def setUp(self) -> None:
        super().setUp()
        self.servers: list[GameServer] = [
            GameServer.objects.create(name=f"server-{index}", address="10.0.0.1", port=7000 + index)
            for index in range(2)
        ]

    def invite(self) -> TestResponse:
        """Anna laedt Bert ein."""
        return self.as_anna.post(INVITATIONS, {"identifier": self.bert.identifier}, format="json")

    def accept(self) -> TestResponse:
        """Bert nimmt Annas Einladung an."""
        return self.as_bert.post(f"{INVITATIONS}{self.anna.identifier}/accept/")

    def occupied(self) -> int:
        """Zahl der belegten Server."""
        return GameServer.objects.filter(is_occupied=True).count()

    def test_einladen_eroeffnet_eine_private_lobby(self) -> None:
        response: TestResponse = self.invite()

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertTrue(response.data["is_host"])
        self.assertIsNone(response.data["second_player_identifier"])
        self.assertTrue(Game.objects.get().is_private)
        # Weder Name noch Passwort des Spiels stehen in der Einladung.
        self.assertEqual(
            self.as_bert.get(INVITATIONS).data,
            {"invitations": [{"from": {"identifier": self.anna.identifier, "name": "anna"}}]},
        )
        self.assertEqual(self.as_anna.get(INVITATIONS).data, {"invitations": []})

    def test_annehmen_setzt_den_gast_in_die_lobby(self) -> None:
        self.invite()

        response: TestResponse = self.accept()

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertFalse(response.data["is_host"])
        self.assertEqual(response.data["second_player_identifier"], self.bert.identifier)
        self.assertFalse(GameInvitation.objects.exists())

    def test_ablehnen_laesst_die_lobby_bestehen(self) -> None:
        self.invite()
        url: str = f"{INVITATIONS}{self.anna.identifier}/"

        self.assertEqual(self.as_bert.delete(url).status_code, status.HTTP_204_NO_CONTENT)

        self.assertEqual(Game.objects.get().host, self.anna)
        self.assertEqual(self.as_bert.delete(url).status_code, status.HTTP_404_NOT_FOUND)
        # Erneut einladen geht erst, wenn Anna die Lobby verlassen hat.
        self.assertEqual(self.invite().status_code, status.HTTP_409_CONFLICT)
        self.as_anna.post("/api/client/game/leave/")
        self.assertEqual(self.invite().status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.occupied(), 1)

    def test_verlassen_zieht_die_einladung_zurueck(self) -> None:
        self.invite()

        self.as_anna.post("/api/client/game/leave/")

        self.assertEqual(self.as_bert.get(INVITATIONS).data, {"invitations": []})
        self.assertEqual(self.accept().status_code, status.HTTP_404_NOT_FOUND)

    def test_einladung_ohne_lobby_erlischt_beim_annehmen(self) -> None:
        self.invite()
        # Das Spiel verschwindet an social vorbei, etwa mit seinem Server.
        Game.objects.all().delete()

        self.assertEqual(self.accept().status_code, status.HTTP_404_NOT_FOUND)
        self.assertFalse(GameInvitation.objects.exists())

    def test_abmelden_des_servers_zieht_die_einladung_zurueck(self) -> None:
        self.invite()
        as_server: APIClient = APIClient()
        authenticate(as_server, User.objects.create(username="server"), SERVER_TOKEN)
        busy: str = Game.objects.get().server.name
        free: str = GameServer.objects.get(is_occupied=False).name

        self.assertEqual(as_server.delete(f"/api/servers/{free}/").status_code, status.HTTP_204_NO_CONTENT)
        self.assertTrue(GameInvitation.objects.exists())

        self.assertEqual(as_server.delete(f"/api/servers/{busy}/").status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Game.objects.exists())
        self.assertFalse(GameInvitation.objects.exists())
        self.assertEqual(as_server.delete(f"/api/servers/{busy}/").status_code, status.HTTP_404_NOT_FOUND)

    def _orphan_invitation(self) -> None:
        """Laedt Bert ein und laesst das Spiel an social vorbei verschwinden."""
        self.invite()
        Game.objects.all().delete()
        GameServer.objects.update(is_occupied=False)

    def test_alte_einladung_oeffnet_kein_spaeteres_spiel_mit_passwort(self) -> None:
        self._orphan_invitation()
        self.as_anna.post("/api/client/game/", {"name": "neu", "password": "geheim"}, format="json")

        self.assertEqual(self.accept().status_code, status.HTTP_404_NOT_FOUND)
        self.assertIsNone(Game.objects.get().second_player)
        self.assertFalse(GameInvitation.objects.exists())

    def test_alte_einladung_verfaellt_mit_der_naechsten(self) -> None:
        self._orphan_invitation()
        carl: Player = self.create_player("carl")
        self.as_anna.post(INVITATIONS, {"identifier": carl.identifier}, format="json")

        self.assertEqual(self.as_bert.get(INVITATIONS).data, {"invitations": []})
        self.assertEqual(self.accept().status_code, status.HTTP_404_NOT_FOUND)
        accepted: TestResponse = self.client_for(carl).post(f"{INVITATIONS}{self.anna.identifier}/accept/")
        self.assertEqual(accepted.status_code, status.HTTP_200_OK)

    def test_alte_einladung_oeffnet_keine_lobby_in_die_der_einladende_nachrueckt(self) -> None:
        self._orphan_invitation()
        carl: Player = self.create_player("carl")
        as_carl: APIClient = self.client_for(carl)
        as_carl.post(INVITATIONS, {"identifier": self.anna.identifier}, format="json")
        self.as_anna.post(f"{INVITATIONS}{carl.identifier}/accept/")
        as_carl.post("/api/client/game/leave/")
        self.assertEqual(Game.objects.get().host, self.anna)

        self.assertEqual(self.accept().status_code, status.HTTP_404_NOT_FOUND)
        self.assertIsNone(Game.objects.get().second_player)

    def test_wer_schon_spielt_kann_nicht_annehmen_behaelt_aber_die_einladung(self) -> None:
        self.invite()
        self.as_bert.post("/api/client/game/", {"name": "eigenes", "password": "geheim"}, format="json")

        self.assertEqual(self.accept().status_code, status.HTTP_409_CONFLICT)
        self.assertTrue(GameInvitation.objects.exists())

    def test_fremde_einladung_kann_man_weder_annehmen_noch_ablehnen(self) -> None:
        self.invite()
        carl: Player = self.create_player("carl")

        accepted: TestResponse = self.client_for(carl).post(f"{INVITATIONS}{self.anna.identifier}/accept/")
        declined: TestResponse = self.client_for(carl).delete(f"{INVITATIONS}{self.anna.identifier}/")

        self.assertEqual(accepted.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(declined.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(GameInvitation.objects.count(), 1)

    def test_ignorierte_belegen_keinen_server(self) -> None:
        self.ignore(self.as_bert, self.anna)

        response: TestResponse = self.invite()

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(response.data, {"detail": "Dieser Spieler ignoriert dich."})
        self.assertFalse(Game.objects.exists())
        self.assertEqual(self.occupied(), 0)

    def test_ignorieren_loescht_die_offene_einladung(self) -> None:
        self.invite()

        self.ignore(self.as_bert, self.anna)

        self.assertFalse(GameInvitation.objects.exists())
        self.assertEqual(Game.objects.get().host, self.anna)

    def test_ungueltige_ziele_belegen_keinen_server(self) -> None:
        identifier: str
        expected: int
        for identifier, expected in (
            (self.anna.identifier, status.HTTP_400_BAD_REQUEST),
            ("gibtsnet", status.HTTP_404_NOT_FOUND),
        ):
            with self.subTest(identifier=identifier):
                response: TestResponse = self.as_anna.post(INVITATIONS, {"identifier": identifier}, format="json")
                self.assertEqual(response.status_code, expected)
        self.assertEqual(self.occupied(), 0)
