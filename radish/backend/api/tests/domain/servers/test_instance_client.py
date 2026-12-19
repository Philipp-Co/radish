import json
import unittest
from unittest import mock

from django_guid import clear_guid, set_guid

from api.domain.maps.saving import create_map
from api.domain.maps.world import world_document
from api.domain.servers import instance_client, service_token
from api.models import Equipment, Game, GameMap, TerrainCode, TerrainType, Weapon
from api.tests.game_test_case import GameTestCase
from api.tests.helpers import SPIELSTART_SCHEMA, find_by
from api.tests.map_helpers import save_furt

try:
    import jsonschema
except ImportError:  # wie die ctest-Schema-Tests: ohne Werkzeug entfaellt nur der Test
    # Ohne Werkzeug ist das Modul None; die Tests pruefen das per skipUnless.
    jsonschema = None  # type: ignore[assignment]


# Jede Testmethode zaehlt als oeffentliche Methode.
# pylint: disable-next=too-many-public-methods
class InstanceClientTests(GameTestCase):
    """instance_client.start_game: Ziel-URL, Payload und Fehlerfaelle."""

    def setUp(self) -> None:
        super().setUp()
        self.game = self.open_game()
        self.join(self.game)
        self.game.refresh_from_db()
        # Ein Feld Wiese: steht auf keinem Tile-Typ, den ein Test hier loescht.
        self.game_map: GameMap = create_map(
            {"name": "Wiese", "rows": [["meadow"]], "heights": [[0]], "victory_tiles": []}
        )
        # Das Token des Backends fuer die Instanz-API (service_token, eigene Tests).
        self.access_token: mock.MagicMock = self.enterContext(
            mock.patch("api.domain.servers.service_token.access_token", return_value="backend-token")
        )

    def document(self) -> instance_client.GameStartDocument:
        """Das Startdokument des Spiels aus setUp auf der Karte von dort."""
        return instance_client.game_start_document(self.game, self.game_map)

    @mock.patch("api.domain.servers.instance_client.requests.post")
    def test_start_posts_game_start_document(self, post: mock.MagicMock) -> None:
        post.return_value = mock.Mock(status_code=200)

        self.game.host_zucchini_code = "00000000000000aa"
        self.game.second_player_zucchini_code = "00000000000000bb"

        instance_client.start_game(self.game, self.game_map)

        url: str = post.call_args.args[0]
        self.assertEqual(url, "http://instanz:8000/api/instances/game-instance-1/game/start/")
        sent: instance_client.GameStartRequest = post.call_args.kwargs["json"]
        # Die Spieldaten nach dem Schema, die Codes daneben -- nicht darin.
        self.assertEqual(sent["spieldaten"], self.document()["spieldaten"])
        self.assertEqual(sent["zugangscodes"], ["00000000000000aa", "00000000000000bb"])
        self.assertEqual(sent["welt"], world_document(self.game_map))

    def test_document_carries_players_and_army_values(self) -> None:
        self.game.host.name = "host-name"
        self.game.host.save()

        host: instance_client.PlayerDocument
        guest: instance_client.PlayerDocument
        host, guest = self.document()["spieldaten"]

        self.assertEqual((host["name"], host["kennung"]), ("host-name", self.game.host.identifier))
        # Ohne Keycloak-Namen ersatzweise die Kennung.
        self.assertEqual(guest["name"], self.player.identifier)
        self.assertEqual(guest["kennung"], self.player.identifier)
        army: instance_client.ArmyDocument = guest["armee"]
        self.assertEqual((army["name"], army["spezies"]), ("Erste Kompanie", "Menschen"))
        unit: instance_client.UnitDocument = army["einheiten"][0]
        self.assertEqual(
            (unit["typ"], unit["bewegung"], unit["sichtweite"], unit["kann_ziele_einnehmen"]),
            ("Trupp", 6, 4, True),
        )
        # Der Trupp hat kein Bild: leer, nicht fehlend.
        self.assertEqual(unit["bild"], "")
        leader: instance_client.EntityDocument = next(e for e in unit["entitaeten"] if e["profil"] == "Anfuehrer")
        self.assertEqual(
            (leader["leben"], leader["ruestung"], leader["widerstand"], leader["staerke"],
             leader["genauigkeit"]),
            (2, 3, 3, 4, 3),
        )

    def test_document_carries_values_with_equipment(self) -> None:
        # Der Anfuehrer traegt das Medipack und ein Gewehr (squad_payload).
        Equipment.objects.filter(pk=self.medkit.pk).update(
            armor_modifier=1, accuracy_modifier=-4, weapon_range_modifier=6, weapon_shots_modifier=1
        )

        guest: instance_client.PlayerDocument = self.document()["spieldaten"][1]

        entities: list[instance_client.EntityDocument] = guest["armee"]["einheiten"][0]["entitaeten"]
        leader: instance_client.EntityDocument = find_by(entities, profil="Anfuehrer")
        # Ruestung 3 + 1, Genauigkeit 3 - 4 nicht unter 0.
        self.assertEqual((leader["ruestung"], leader["genauigkeit"]), (4, 0))
        self.assertEqual(leader["ausruestung"], [{"name": "Medipack"}])
        rifle: instance_client.WeaponDocument = leader["waffen"][0]
        self.assertEqual(
            (rifle["schuesse"], rifle["staerke"], rifle["max_reichweite"]), (2, 3, 30)
        )
        # Der Soldat ohne Ausruestung behaelt die Werte aus dem Katalog.
        soldier: instance_client.EntityDocument = find_by(entities, profil="Soldat")
        self.assertEqual((soldier["ruestung"], soldier["genauigkeit"]), (3, 4))
        self.assertEqual(soldier["waffen"][0]["max_reichweite"], 24)

    def test_document_carries_preparation_of_weapon(self) -> None:
        # Der Anfuehrer traegt ein Gewehr (squad_payload).
        Weapon.objects.filter(pk=self.rifle.pk).update(requires_preparation=True)

        guest: instance_client.PlayerDocument = self.document()["spieldaten"][1]

        entities: list[instance_client.EntityDocument] = guest["armee"]["einheiten"][0]["entitaeten"]
        rifle: instance_client.WeaponDocument = find_by(entities, profil="Anfuehrer")["waffen"][0]
        self.assertEqual(rifle["name"], "Gewehr")
        self.assertTrue(rifle["vorbereitung"])
        # Die anderen Waffen brauchen keine.
        others = [w["vorbereitung"] for e in entities for w in e["waffen"] if w["name"] != "Gewehr"]
        self.assertNotIn(True, others)

    def test_document_carries_indirect_fire_of_weapon(self) -> None:
        # Der Anfuehrer traegt ein Gewehr (squad_payload).
        Weapon.objects.filter(pk=self.rifle.pk).update(indirect_fire=True)

        guest: instance_client.PlayerDocument = self.document()["spieldaten"][1]

        entities: list[instance_client.EntityDocument] = guest["armee"]["einheiten"][0]["entitaeten"]
        rifle: instance_client.WeaponDocument = find_by(entities, profil="Anfuehrer")["waffen"][0]
        self.assertEqual(rifle["name"], "Gewehr")
        self.assertTrue(rifle["indirekt"])
        # Die anderen Waffen feuern direkt.
        others: list[bool] = [w["indirekt"] for e in entities for w in e["waffen"] if w["name"] != "Gewehr"]
        self.assertNotIn(True, others)

    def test_document_carries_sprite_of_unit_type(self) -> None:
        self.squad.sprite = "heavy_tank"
        self.squad.save(update_fields=["sprite"])

        guest: instance_client.PlayerDocument = self.document()["spieldaten"][1]

        self.assertEqual(guest["armee"]["einheiten"][0]["bild"], "heavy_tank")

    def test_document_query_count_is_constant(self) -> None:
        game: Game = Game.objects.select_related("host", "second_player").get(pk=self.game.pk)
        # Armeen samt Spezies, Einheiten mit Typ, Entitaeten mit Profil,
        # Waffen, Ausruestung, dazu das Gelaende und die Felder der Karte --
        # unabhaengig von der Groesse der Armeen und der Karte.
        with self.assertNumQueries(7):
            instance_client.game_start_document(game, self.game_map)

    @unittest.skipUnless(jsonschema, "jsonschema nicht installiert")
    def test_document_matches_schema(self) -> None:
        self.game.host.name = "host-name"
        self.game.host.save()
        schema: dict[str, object] = json.loads(SPIELSTART_SCHEMA.read_text())

        jsonschema.validate(self.document(), schema)

    def test_dokument_traegt_die_karte(self) -> None:
        furt: GameMap = save_furt()

        welt: object = instance_client.game_start_document(self.game, furt)["welt"]

        self.assertEqual(
            welt,
            {
                "version": 1,
                "rows": [":^~", "+:_"],
                "heights": ["020", "100"],
                "victory_tiles": [{"x": 0, "y": 1}],
            },
        )

    def test_document_carries_the_terrain(self) -> None:
        TerrainType.objects.filter(code="forest").update(movement_modifier=-2, cover=4)

        terrain: list[instance_client.TerrainDocument] = self.document()["gelaende"]

        # Jeder Typ genau einmal, in der Reihenfolge des Spiels.
        self.assertEqual([entry["typ"] for entry in terrain], TerrainCode.values)
        forest: instance_client.TerrainDocument = find_by(terrain, typ="forest")
        self.assertEqual(
            forest, {"typ": "forest", "bewegung": -2, "deckung": 4, "unbegehbar": False, "sichtblockierend": True}
        )
        deep: instance_client.TerrainDocument = find_by(terrain, typ="water_deep")
        self.assertTrue(deep["unbegehbar"])
        self.assertFalse(deep["sichtblockierend"])

    @mock.patch("api.domain.servers.instance_client.requests.post")
    def test_start_passes_correlation_id_on(self, post: mock.MagicMock) -> None:
        post.return_value = mock.Mock(status_code=200)
        set_guid("3f2a9c0e5b7d41e800000000000002a1")
        try:
            instance_client.start_game(self.game, self.game_map)
        finally:
            clear_guid()
        self.assertEqual(
            post.call_args.kwargs["headers"],
            {"Authorization": "Bearer backend-token", "X-Correlation-Id": "3f2a9c0e5b7d41e800000000000002a1"},
        )

    @mock.patch("api.domain.servers.instance_client.requests.post")
    def test_start_without_request_sends_no_correlation_id(self, post: mock.MagicMock) -> None:
        post.return_value = mock.Mock(status_code=200)
        clear_guid()
        instance_client.start_game(self.game, self.game_map)
        self.assertEqual(post.call_args.kwargs["headers"], {"Authorization": "Bearer backend-token"})

    @mock.patch("api.domain.servers.instance_client.requests.post")
    def test_cancel_passes_correlation_id_on(self, post: mock.MagicMock) -> None:
        post.return_value = mock.Mock(ok=True)
        set_guid("3f2a9c0e5b7d41e800000000000002a1")
        try:
            instance_client.cancel_game(self.server)
        finally:
            clear_guid()
        self.assertEqual(
            post.call_args.kwargs["headers"],
            {"Authorization": "Bearer backend-token", "X-Correlation-Id": "3f2a9c0e5b7d41e800000000000002a1"},
        )

    @mock.patch("api.domain.servers.instance_client.requests.post")
    def test_start_ohne_token_scheitert(self, post: mock.MagicMock) -> None:
        self.access_token.side_effect = service_token.ServiceTokenError("Keycloak nicht erreichbar")

        with self.assertRaises(instance_client.InstanceError):
            instance_client.start_game(self.game, self.game_map)
        post.assert_not_called()

    @mock.patch("api.domain.servers.instance_client.requests.post")
    def test_abbruch_ohne_token_wird_nur_geloggt(self, post: mock.MagicMock) -> None:
        self.access_token.side_effect = service_token.ServiceTokenError("Keycloak nicht erreichbar")

        with self.assertLogs("api.domain.servers.instance_client", "WARNING"):
            instance_client.cancel_game(self.server)
        post.assert_not_called()

    @mock.patch("api.domain.servers.service_token.forget")
    @mock.patch("api.domain.servers.instance_client.requests.post")
    def test_abgelehntes_token_wird_verworfen(self, post: mock.MagicMock, forget: mock.MagicMock) -> None:
        post.return_value = mock.Mock(status_code=401, text="Token abgelehnt")

        with self.assertRaises(instance_client.InstanceError):
            instance_client.start_game(self.game, self.game_map)
        forget.assert_called_once_with()

    @mock.patch("api.domain.servers.instance_client.requests.post")
    def test_start_without_terrain_type_fails(self, post: mock.MagicMock) -> None:
        TerrainType.objects.filter(code="road").delete()

        with self.assertRaises(instance_client.InstanceError):
            instance_client.start_game(self.game, self.game_map)
        post.assert_not_called()

    @mock.patch("api.domain.servers.instance_client.requests.post")
    def test_start_without_control_url_fails(self, post: mock.MagicMock) -> None:
        self.server.control_url = ""
        self.server.save()
        self.game.refresh_from_db()

        with self.assertRaises(instance_client.InstanceError):
            instance_client.start_game(self.game, self.game_map)
        post.assert_not_called()

    @mock.patch("api.domain.servers.instance_client.requests.post")
    def test_start_without_instance_name_fails(self, post: mock.MagicMock) -> None:
        self.server.instance_name = ""
        self.server.save()
        self.game.refresh_from_db()

        with self.assertRaises(instance_client.InstanceError):
            instance_client.start_game(self.game, self.game_map)
        post.assert_not_called()

    @mock.patch("api.domain.servers.instance_client.requests.post")
    def test_start_rejected_by_instance_fails(self, post: mock.MagicMock) -> None:
        post.return_value = mock.Mock(status_code=400, text="kaputt")

        with self.assertRaises(instance_client.InstanceError):
            instance_client.start_game(self.game, self.game_map)
