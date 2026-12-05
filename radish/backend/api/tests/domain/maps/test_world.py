"""
api/domain/maps/world.py: eine Karte als Weltdefinition fuer das Spiel -- und
dass ihre Zeichen zu denen passen, die das Weltformat kennt
(radish/game/schema/world.schema.json).
"""

import json
import re

from django.conf import settings
from django.test import SimpleTestCase, TestCase

from api.domain.maps.saving import create_map
from api.domain.maps.world import TERRAIN_CHARACTERS, WorldDocument, world_document
from api.models import GameMap, TerrainCode
from api.tests.helpers import create_test_catalog
from api.tests.map_helpers import save_furt

WORLD_SCHEMA = settings.BASE_DIR.parent / "game" / "schema" / "world.schema.json"


class TerrainCharacterTests(SimpleTestCase):
    def test_jeder_typ_hat_ein_eigenes_zeichen(self) -> None:
        self.assertEqual(set(TERRAIN_CHARACTERS), set(TerrainCode.values))
        self.assertEqual(len(set(TERRAIN_CHARACTERS.values())), len(TERRAIN_CHARACTERS))

    def test_zeichen_sind_die_des_weltformats(self) -> None:
        schema: dict[str, dict[str, dict[str, str]]] = json.loads(WORLD_SCHEMA.read_text())
        # "^[_.~,:^=H+*#;]+$" -- die Zeichenklasse ohne Anker und Wiederholung.
        pattern: str = schema["$defs"]["terrainRow"]["pattern"]
        match: re.Match[str] | None = re.fullmatch(r"\^\[(.+)\]\+\$", pattern)
        assert match is not None, pattern
        self.assertEqual(set(TERRAIN_CHARACTERS.values()), set(match.group(1)))


class WorldDocumentTests(TestCase):
    def setUp(self) -> None:
        create_test_catalog()

    def test_karte_als_weltdefinition(self) -> None:
        document: WorldDocument = world_document(save_furt())

        self.assertEqual(
            document,
            {
                "version": 1,
                "rows": [":^~", "+:_"],
                "heights": ["020", "100"],
                "victory_tiles": [{"x": 0, "y": 1}],
            },
        )

    def test_jeder_typ_wird_zu_seinem_zeichen(self) -> None:
        codes: list[str] = list(TerrainCode.values)
        game_map: GameMap = create_map(
            {"name": "Alles", "rows": [codes], "heights": [[0] * len(codes)], "victory_tiles": []}
        )

        self.assertEqual(world_document(game_map)["rows"], ["_.~,:^=H+*#;"])
