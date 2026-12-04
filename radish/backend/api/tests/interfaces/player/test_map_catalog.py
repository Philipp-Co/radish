from rest_framework import status
from rest_framework.test import APITestCase

from api.models import GameMap
from api.tests.helpers import ADMIN_TOKEN, PLAYER_TOKEN, TestResponse, User, authenticate, create_test_catalog
from api.tests.map_helpers import FURT_DOCUMENT, furt_payload, save_furt


class MapCatalogTests(APITestCase):
    """
    map_views: die Karten fuer die Spieler, nur lesend und nur mit "Player".
    Admins lesen sie unter admin/maps/ (test_map_admin.py) -- der Testnutzer
    radish-admin hat die Rolle Player nicht.
    """

    def setUp(self) -> None:
        create_test_catalog()
        save_furt()
        self.player_user = User.objects.create(username="player-user")
        authenticate(self.client, self.player_user, PLAYER_TOKEN)

    def test_ohne_anmeldung_gibt_es_nichts(self) -> None:
        self.client.logout()

        self.assertEqual(self.client.get("/api/client/maps/").status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(self.client.get("/api/client/maps/Furt/").status_code, status.HTTP_401_UNAUTHORIZED)

    def test_ohne_spielerrolle_gibt_es_nichts(self) -> None:
        authenticate(self.client, self.player_user, ADMIN_TOKEN)

        self.assertEqual(self.client.get("/api/client/maps/").status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.client.get("/api/client/maps/Furt/").status_code, status.HTTP_403_FORBIDDEN)

    def test_spieler_sieht_die_namen(self) -> None:
        save_furt("Anger")

        response: TestResponse = self.client.get("/api/client/maps/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, {"maps": ["Anger", "Furt"]})

    def test_spieler_holt_eine_karte(self) -> None:
        response: TestResponse = self.client.get("/api/client/maps/Furt/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, FURT_DOCUMENT)

    def test_unbekannte_karte_gibt_es_nicht(self) -> None:
        self.assertEqual(self.client.get("/api/client/maps/Steg/").status_code, status.HTTP_404_NOT_FOUND)

    def test_spieler_kann_nicht_schreiben(self) -> None:
        response: TestResponse = self.client.post("/api/client/maps/", furt_payload("Steg"), format="json")
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        response = self.client.put("/api/client/maps/Furt/", furt_payload("Steg"), format="json")
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        self.assertEqual(self.client.delete("/api/client/maps/Furt/").status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

        self.assertEqual(list(GameMap.objects.values_list("name", flat=True)), ["Furt"])
