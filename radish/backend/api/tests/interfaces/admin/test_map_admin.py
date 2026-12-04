from urllib.parse import quote

from rest_framework import status
from rest_framework.test import APITestCase

from api.models import GameMap, GameMapTile
from api.tests.helpers import ADMIN_TOKEN, PLAYER_TOKEN, TestResponse, User, authenticate, create_test_catalog
from api.tests.map_helpers import FURT_DOCUMENT, MapPayload, furt_payload, save_furt


def _url(name: str) -> str:
    return f"/api/admin/maps/{quote(name)}/"


# Karten, die das Spiel nicht laden wuerde, je mit dem Feld, unter dem die
# Meldung steht -- Abwandlungen von furt_payload().
INVALID_MAPS: list[tuple[str, MapPayload]] = [
    ("name", {**furt_payload(), "name": ""}),
    ("name", {**furt_payload(), "name": "Furt/Nord"}),
    ("name", {**furt_payload(), "name": "a" * 129}),
    ("rows", {**furt_payload(), "rows": []}),
    ("rows", {**furt_payload(), "rows": [[]]}),
    ("rows", {**furt_payload(), "rows": [["meadow"]] * 17, "heights": [[0]] * 17, "victory_tiles": []}),
    ("rows", {**furt_payload(), "rows": [["meadow"] * 17], "heights": [[0] * 17], "victory_tiles": []}),
    ("rows", {**furt_payload(), "rows": [["meadow", "meadow"], ["meadow"]]}),
    ("rows", {**furt_payload(), "rows": [["meadow", "lava", "meadow"], ["road", "meadow", "void"]]}),
    ("heights", {**furt_payload(), "heights": [[0, 0, 0]]}),
    ("heights", {**furt_payload(), "heights": [[0, 10, 0], [0, 0, 0]]}),
    ("heights", {**furt_payload(), "heights": [[0, -1, 0], [0, 0, 0]]}),
    ("heights", {**furt_payload(), "heights": [[0, 0, 0], [0, 0, 1]]}),
    ("victory_tiles", {**furt_payload(), "victory_tiles": [{"x": 3, "y": 0}]}),
    ("victory_tiles", {**furt_payload(), "victory_tiles": [{"x": -1, "y": 0}]}),
    ("victory_tiles", {**furt_payload(), "victory_tiles": [{"x": 2, "y": 0}]}),
    ("victory_tiles", {**furt_payload(), "victory_tiles": [{"x": 0, "y": 1}, {"x": 0, "y": 1}]}),
]


class AdminMapTests(APITestCase):
    """
    admin_map_views: Karten anlegen, ganz ersetzen, loeschen und lesen, nur mit
    "Radish-Admin". Die Tile-Typen kommen aus create_test_catalog().
    """

    def setUp(self) -> None:
        create_test_catalog()
        self.admin_user = User.objects.create(username="radish-admin-user")
        authenticate(self.client, self.admin_user, ADMIN_TOKEN)

    def test_ohne_anmeldung_gibt_es_nichts(self) -> None:
        self.client.logout()

        self.assertEqual(self.client.get("/api/admin/maps/").status_code, status.HTTP_401_UNAUTHORIZED)

    def test_spielerrolle_reicht_nicht(self) -> None:
        save_furt()
        authenticate(self.client, self.admin_user, PLAYER_TOKEN)

        self.assertEqual(self.client.get("/api/admin/maps/").status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.client.get(_url("Furt")).status_code, status.HTTP_403_FORBIDDEN)
        response: TestResponse = self.client.post("/api/admin/maps/", furt_payload("Neu"), format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        response = self.client.put(_url("Furt"), furt_payload(), format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.client.delete(_url("Furt")).status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(GameMap.objects.count(), 1)

    def test_admin_legt_eine_karte_an(self) -> None:
        response: TestResponse = self.client.post("/api/admin/maps/", furt_payload(), format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data, FURT_DOCUMENT)
        self.assertEqual(GameMapTile.objects.filter(game_map__name="Furt").count(), 6)

    def test_hoehen_und_siegfelder_sind_freiwillig(self) -> None:
        payload: MapPayload = furt_payload()
        del payload["heights"]
        del payload["victory_tiles"]

        response: TestResponse = self.client.post("/api/admin/maps/", payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["heights"], [[0, 0, 0], [0, 0, 0]])
        self.assertEqual(response.data["victory_tiles"], [])

    def test_liste_enthaelt_nur_die_namen(self) -> None:
        save_furt("Furt")
        save_furt("Bruecke")

        response: TestResponse = self.client.get("/api/admin/maps/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, {"maps": ["Bruecke", "Furt"]})

    def test_karte_ueber_ihren_namen_holen(self) -> None:
        save_furt("Lichtung im Wäldchen")

        response: TestResponse = self.client.get(_url("Lichtung im Wäldchen"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, {**FURT_DOCUMENT, "name": "Lichtung im Wäldchen"})

    def test_name_darf_128_zeichen_lang_sein(self) -> None:
        name: str = "Ödland " + "ä" * 121

        response: TestResponse = self.client.post("/api/admin/maps/", furt_payload(name), format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(len(name), 128)
        self.assertEqual(self.client.get(_url(name)).data["name"], name)

    def test_unbekannte_karte_gibt_es_nicht(self) -> None:
        save_furt()

        self.assertEqual(self.client.get(_url("Steg")).status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(self.client.get(_url("furt")).status_code, status.HTTP_404_NOT_FOUND)
        response: TestResponse = self.client.put(_url("Steg"), furt_payload("Steg"), format="json")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(self.client.delete(_url("Steg")).status_code, status.HTTP_404_NOT_FOUND)

    def test_ersetzen_aendert_name_groesse_und_felder(self) -> None:
        save_furt()
        payload: MapPayload = {"name": "Steg", "rows": [["road", "road"]], "heights": [[1, 1]]}

        response: TestResponse = self.client.put(_url("Furt"), payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        expected: dict[str, object] = {
            "name": "Steg", "width": 2, "height": 1, "rows": [["road", "road"]], "heights": [[1, 1]],
            "victory_tiles": [],
        }
        self.assertEqual(response.data, expected)
        self.assertEqual(self.client.get(_url("Furt")).status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(self.client.get(_url("Steg")).data, expected)
        self.assertEqual(GameMapTile.objects.count(), 2)

    def test_loeschen_entfernt_karte_und_felder(self) -> None:
        save_furt()

        response: TestResponse = self.client.delete(_url("Furt"))

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(GameMap.objects.exists())
        self.assertFalse(GameMapTile.objects.exists())

    def test_name_ist_eindeutig(self) -> None:
        save_furt("Furt")
        save_furt("Steg")

        response: TestResponse = self.client.post("/api/admin/maps/", furt_payload("Furt"), format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data["name"], ["Eine Karte mit diesem Namen gibt es schon."])
        response = self.client.put(_url("Steg"), furt_payload("Furt"), format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("name", response.data)

        response = self.client.put(_url("Furt"), furt_payload("Furt"), format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_ungueltige_karten_werden_abgewiesen(self) -> None:
        field: str
        payload: MapPayload
        for field, payload in INVALID_MAPS:
            with self.subTest(field=field, payload=payload):
                response: TestResponse = self.client.post("/api/admin/maps/", payload, format="json")
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn(field, response.data)
        self.assertFalse(GameMap.objects.exists())

    def test_ungueltiges_ersetzen_laesst_die_karte_stehen(self) -> None:
        save_furt()
        payload: MapPayload = {**furt_payload("Steg"), "rows": [["lava"]]}

        response: TestResponse = self.client.put(_url("Furt"), payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(self.client.get(_url("Furt")).data, FURT_DOCUMENT)
