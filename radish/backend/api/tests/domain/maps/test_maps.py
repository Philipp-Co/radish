"""
api/domain/maps/: die Regeln, mit denen das Spiel eine Welt laedt
(rules.map_problems), und dass eine gespeicherte Karte als dasselbe Dokument
zurueckkommt (saving.py, document.py).
"""

from django.test import SimpleTestCase, TestCase

from api.domain.maps.document import MapContent, MapDocument, map_document, map_names
from api.domain.maps.rules import VICTORY_TERRAIN, map_problems
from api.domain.maps.saving import replace_map
from api.models import GameMap, GameMapTile, TerrainCode
from api.tests.helpers import create_test_catalog
from api.tests.map_helpers import FURT_DOCUMENT, save_furt


def _furt() -> MapContent:
    """Die Karte aus map_helpers.furt_payload(), frisch zum Veraendern."""
    return {
        "name": "Furt",
        "rows": [["meadow", "forest", "water_shallow"], ["road", "meadow", "void"]],
        "heights": [[0, 2, 0], [1, 0, 0]],
        "victory_tiles": [{"x": 0, "y": 1}],
    }


class MapRuleTests(SimpleTestCase):
    def test_gueltige_karte_hat_keine_probleme(self) -> None:
        self.assertEqual(map_problems(_furt(), TerrainCode.values), {})

    def test_zeilen_muessen_gleich_lang_sein(self) -> None:
        content: MapContent = _furt()
        content["rows"][1].append("meadow")

        self.assertEqual(map_problems(content, TerrainCode.values), {"rows": ["Alle Zeilen muessen gleich lang sein."]})

    def test_unbekannte_typen_werden_je_einmal_gemeldet(self) -> None:
        content: MapContent = _furt()
        content["rows"] = [["lava", "meadow", "lava"], ["road", "sumpf", "void"]]

        self.assertEqual(
            map_problems(content, TerrainCode.values),
            {"rows": ["Unbekannter Tile-Typ „lava“.", "Unbekannter Tile-Typ „sumpf“."]},
        )

    def test_bekannt_ist_nur_was_in_der_tabelle_steht(self) -> None:
        known: list[str] = [code for code in TerrainCode.values if code != "forest"]

        self.assertEqual(map_problems(_furt(), known), {"rows": ["Unbekannter Tile-Typ „forest“."]})

    def test_hoehen_brauchen_dasselbe_raster(self) -> None:
        content: MapContent = _furt()
        content["heights"] = [[0, 2, 0]]

        self.assertEqual(
            map_problems(content, TerrainCode.values),
            {"heights": ["Die Hoehen muessen dasselbe Raster haben wie die Zeilen."]},
        )

    def test_feld_ohne_gelaende_hat_keine_hoehe(self) -> None:
        content: MapContent = _furt()
        content["heights"][1][2] = 3

        self.assertEqual(
            map_problems(content, TerrainCode.values),
            {"heights": ["Feld (2, 1) hat kein Gelaende und deshalb keine Hoehe -- dort muss 0 stehen."]},
        )

    def test_siegfeld_liegt_in_der_karte(self) -> None:
        content: MapContent = _furt()
        content["victory_tiles"] = [{"x": 3, "y": 0}, {"x": 0, "y": 2}]

        self.assertEqual(
            map_problems(content, TerrainCode.values),
            {"victory_tiles": ["Siegfeld (3, 0) liegt ausserhalb der Karte.",
                               "Siegfeld (0, 2) liegt ausserhalb der Karte."]},
        )

    def test_siegfeld_kommt_nur_einmal_vor(self) -> None:
        content: MapContent = _furt()
        content["victory_tiles"] = [{"x": 0, "y": 1}, {"x": 1, "y": 1}, {"x": 0, "y": 1}]

        self.assertEqual(
            map_problems(content, TerrainCode.values), {"victory_tiles": ["Siegfeld (0, 1) kommt mehrfach vor."]}
        )

    def test_siegfeld_nur_auf_land(self) -> None:
        code: str
        for code in TerrainCode.values:
            with self.subTest(code=code):
                content: MapContent = _furt()
                content["rows"][1][0] = code
                problems: dict[str, list[str]] = map_problems(content, TerrainCode.values)
                self.assertEqual("victory_tiles" not in problems, code in VICTORY_TERRAIN)
        self.assertEqual(
            set(TerrainCode.values) - VICTORY_TERRAIN, {"void", "water_shallow", "water_deep", "dragons_teeth"}
        )

    def test_meldung_nennt_den_typ(self) -> None:
        content: MapContent = _furt()
        content["victory_tiles"] = [{"x": 2, "y": 0}]

        self.assertEqual(
            map_problems(content, TerrainCode.values),
            {"victory_tiles": ["Siegfeld (2, 0) liegt auf „Seichtes Wasser“ -- ein Siegfeld braucht Land."]},
        )

    def test_mehrere_probleme_zugleich(self) -> None:
        content: MapContent = _furt()
        content["rows"][0][0] = "lava"
        content["heights"][1][2] = 1
        content["victory_tiles"] = [{"x": 2, "y": 1}]

        self.assertEqual(
            set(map_problems(content, TerrainCode.values)), {"rows", "heights", "victory_tiles"}
        )


class MapSavingTests(TestCase):
    def setUp(self) -> None:
        create_test_catalog()

    def test_gespeicherte_karte_kommt_als_dasselbe_dokument_zurueck(self) -> None:
        game_map: GameMap = save_furt()

        document: MapDocument = map_document(game_map)

        self.assertEqual(document, FURT_DOCUMENT)

    def test_jedes_feld_hat_genau_eine_kachel(self) -> None:
        game_map: GameMap = save_furt()

        self.assertEqual((game_map.width, game_map.height), (3, 2))
        self.assertEqual(
            sorted(GameMapTile.objects.filter(game_map=game_map).values_list("x", "y")),
            [(0, 0), (0, 1), (1, 0), (1, 1), (2, 0), (2, 1)],
        )
        road: GameMapTile = GameMapTile.objects.get(game_map=game_map, x=0, y=1)
        self.assertEqual((road.terrain.code, road.z, road.is_victory), ("road", 1, True))

    def test_ersetzen_tauscht_alles_aus(self) -> None:
        game_map: GameMap = save_furt()
        content: MapContent = {"name": "Steg", "rows": [["road"]], "heights": [[4]], "victory_tiles": []}

        replace_map(game_map, content)

        self.assertEqual(GameMap.objects.get().name, "Steg")
        self.assertEqual(GameMapTile.objects.count(), 1)
        self.assertEqual(
            map_document(GameMap.objects.get()),
            {"name": "Steg", "width": 1, "height": 1, "rows": [["road"]], "heights": [[4]], "victory_tiles": []},
        )

    def test_namen_alphabetisch(self) -> None:
        save_furt("Furt")
        save_furt("Bruecke")
        save_furt("Anger")

        self.assertEqual(map_names(), ["Anger", "Bruecke", "Furt"])
