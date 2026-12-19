import threading
import time
from collections.abc import Callable

from django.db import connection, transaction
from rest_framework import status
from rest_framework.test import APITransactionTestCase

from api.models import Army, EntityProfile, Game, GameServer, Player, Species, Unit, UnitEntity, UnitType
from api.tests.helpers import PLAYER_TOKEN, TestResponse, User, authenticate

# So lange haelt der zweite Thread die Sperre auf den Spieler. Ohne Sperre
# in der View ist die Anfrage in dieser Zeit laengst durch.
HOLD_SECONDS: float = 0.5


class MatchmakingRaceTests(APITransactionTestCase):
    """
    Zwei gleichzeitige Anfragen desselben Spielers, etwa ein Doppelklick:
    er darf nur in einem Spiel landen (siehe
    client_views._lock_player_outside_games).

    Ein zweiter Thread spielt die erste Anfrage: er sperrt die Zeile des
    Spielers wie die View, wartet HOLD_SECONDS und legt dann ein Spiel mit
    ihm als Host auf first_server an (schon in setUp belegt, so wie es die
    erste Anfrage vorher getan haette). Die zweite Anfrage laeuft waehrenddessen ueber die API und muss auf
    die Sperre warten. APITransactionTestCase, weil der zweite Thread eine
    eigene Verbindung hat und nur bestaetigte Daten sieht.
    """

    def setUp(self) -> None:
        self.user = User.objects.create(username="doppelklick")
        authenticate(self.client, self.user, PLAYER_TOKEN)
        self.player = Player.objects.create(user=self.user)
        self.army = self._army_for(self.player)
        self.first_server = GameServer.objects.create(
            name="server-a", address="10.0.0.1", port=7000, control_url="http://instanz-a:8000",
            instance_name="game-instance-1", is_occupied=True,
        )
        self.second_server = GameServer.objects.create(
            name="server-b", address="10.0.0.2", port=7000, control_url="http://instanz-b:8000",
            instance_name="game-instance-2",
        )

    def _army_for(self, player: Player) -> Army:
        """Die kleinste Armee, die ein Spiel annimmt: eine Einheit mit einem Spaeher (8 Punkte)."""
        humans: Species = Species.objects.get_or_create(name="Menschen")[0]
        scouts: UnitType = UnitType.objects.get_or_create(
            species=humans, name="Spaeher", min_entities=1, max_entities=3, movement=8, sight_range=10
        )[0]
        scout: EntityProfile = EntityProfile.objects.get_or_create(
            unit_type=scouts, name="Spaeher", health=1, armor=2, toughness=3, strength=3, accuracy=3,
            equipment_slots=0, weapon_slots=0, cost=8,
        )[0]
        army: Army = Army.objects.create(player=player, name="Vorhut", species=humans)
        unit: Unit = Unit.objects.create(army=army, position=0, unit_type=scouts)
        UnitEntity.objects.create(unit=unit, position=0, profile=scout)
        return army

    def _first_request(self, locked: threading.Event) -> None:
        """Die erste Anfrage im zweiten Thread: sperren, warten, Spiel anlegen."""
        try:
            with transaction.atomic():
                Player.objects.select_for_update(no_key=True).get(pk=self.player.pk)
                locked.set()
                time.sleep(HOLD_SECONDS)
                Game.objects.create(
                    name="erstes", password="geheim", server=self.first_server, host=self.player,
                    points_limit=500, host_army=self.army,
                )
        finally:
            connection.close()

    def _race(self, second_request: Callable[[], TestResponse]) -> TestResponse:
        locked: threading.Event = threading.Event()
        first: threading.Thread = threading.Thread(target=self._first_request, args=(locked,))
        first.start()
        self.assertTrue(locked.wait(timeout=5))
        response: TestResponse = second_request()
        first.join()
        return response

    def _create_game(self) -> TestResponse:
        return self.client.post(
            "/api/client/game/",
            {"name": "zweites", "password": "geheim", "points_limit": 500, "army_id": self.army.id},
            format="json",
        )

    def _join_open_game(self) -> TestResponse:
        host: Player = Player.objects.create(user=User.objects.create(username="host-user"))
        GameServer.objects.filter(pk=self.second_server.pk).update(is_occupied=True)
        Game.objects.create(
            name="offen", password="geheim", server=self.second_server, host=host,
            points_limit=500, host_army=self._army_for(host),
        )
        return self.client.post(
            "/api/client/game/join/",
            {"name": "offen", "password": "geheim", "army_id": self.army.id},
            format="json",
        )

    def test_doppelt_erstellen_ergibt_ein_spiel(self) -> None:
        response: TestResponse = self._race(self._create_game)

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT, response.data)
        self.assertEqual(list(Game.objects.values_list("name", flat=True)), ["erstes"])
        self.second_server.refresh_from_db()
        self.assertFalse(self.second_server.is_occupied)

    def test_beitreten_waehrend_erstellen_scheitert(self) -> None:
        response: TestResponse = self._race(self._join_open_game)

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT, response.data)
        open_game: Game = Game.objects.get(name="offen")
        self.assertIsNone(open_game.second_player_id)
