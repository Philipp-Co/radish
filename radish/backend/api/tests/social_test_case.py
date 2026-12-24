from django.contrib.auth.base_user import AbstractBaseUser
from django.test import TestCase
from rest_framework.test import APIClient

from api.models import Player
from api.tests.helpers import PLAYER_TOKEN, TestResponse, TestToken, User, authenticate


class SocialTestCase(TestCase):
    """
    Zwei Spieler, "anna" und "bert", je mit eigenem Client -- Grundlage fuer die
    Tests des Freundesystems.
    """

    def setUp(self) -> None:
        self.anna: Player = self.create_player("anna")
        self.bert: Player = self.create_player("bert")
        self.as_anna: APIClient = self.client_for(self.anna)
        self.as_bert: APIClient = self.client_for(self.bert)

    def create_player(self, name: str) -> Player:
        """Legt einen Player samt Django-User an."""
        return Player.objects.create(user=User.objects.create(username=f"sub-{name}"), name=name)

    def client_for(self, player: Player) -> APIClient:
        """Ein Client, der als dieser Spieler angemeldet ist."""
        client: APIClient = APIClient()
        user: AbstractBaseUser = player.user
        token: TestToken = {**PLAYER_TOKEN, "preferred_username": player.name}
        authenticate(client, user, token)
        return client

    def befriend(self, client: APIClient, other: Player) -> TestResponse:
        """Fragt die Freundschaft an oder bestaetigt sie."""
        return client.post(f"/api/client/friends/{other.identifier}/")

    def ignore(self, client: APIClient, other: Player) -> TestResponse:
        """Laesst den angemeldeten Spieler den anderen ignorieren."""
        return client.post(f"/api/client/ignored/{other.identifier}/")

    def names(self, client: APIClient) -> dict[str, list[str]]:
        """Die Listen aus GET friends/, auf die Namen gekuerzt."""
        response: TestResponse = client.get("/api/client/friends/")
        return {key: [entry["name"] for entry in entries] for key, entries in response.data.items()}
