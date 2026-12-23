from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from api.models import Player
from api.tests.helpers import PLAYER_TOKEN, TestResponse, User, authenticate


class PlayerSearchTests(TestCase):
    """
    Spielersuche fuer das Freundesystem: findet genau den Spieler mit dem ganzen
    Namen, gibt nur Kennung und Name heraus und nie den Suchenden selbst.
    """

    def setUp(self) -> None:
        self.client: APIClient = APIClient()
        authenticate(
            self.client,
            User.objects.create(username="sub-anna"),
            {**PLAYER_TOKEN, "preferred_username": "anna"},
        )

    def create_player(self, sub: str, name: str) -> Player:
        """Legt einen Player samt Django-User (username = Keycloaks "sub") an."""
        return Player.objects.create(user=User.objects.create(username=sub), name=name)

    def search(self, name: str) -> TestResponse:
        """Sucht als "anna" nach dem Namen."""
        return self.client.get("/api/client/players/", {"name": name})

    def test_ganzer_name_findet_den_spieler_ohne_interne_felder(self) -> None:
        bert: Player = self.create_player("sub-bert", "bert")
        name: str
        for name in ("bert", "BERT"):
            with self.subTest(name=name):
                response: TestResponse = self.search(name)

                self.assertEqual(response.status_code, status.HTTP_200_OK)
                self.assertEqual(response.data, {"identifier": bert.identifier, "name": "bert"})

    def test_unbekannter_name_und_namensteile_ergeben_404(self) -> None:
        self.create_player("sub-bert", "bert")
        # "ber%" und "b_rt" waeren Muster, falls die Suche ein LIKE ohne Maskierung waere.
        name: str
        for name in ("carla", "ber", "ber%", "b_rt"):
            with self.subTest(name=name):
                response: TestResponse = self.search(name)

                self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
                self.assertEqual(response.data, {"detail": "Es gibt keinen Spieler mit diesem Namen."})

    def test_man_findet_sich_nicht_selbst(self) -> None:
        response: TestResponse = self.search("anna")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(response.data, {"detail": "Das bist du selbst."})

    def test_bei_doppeltem_namen_gilt_der_neueste_spieler(self) -> None:
        self.create_player("sub-alt", "bert")
        newest: Player = self.create_player("sub-neu", "bert")

        self.assertEqual(self.search("bert").data["identifier"], newest.identifier)

    def test_ohne_namen_ist_es_ein_feldfehler(self) -> None:
        # Ein Player ohne Namen darf ueber die leere Suche nicht auffindbar sein.
        self.create_player("sub-namenlos", "")
        response: TestResponse
        for response in (self.search(""), self.search("  "), self.client.get("/api/client/players/")):
            with self.subTest(data=response.data):
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertEqual(list(response.data), ["name"])
