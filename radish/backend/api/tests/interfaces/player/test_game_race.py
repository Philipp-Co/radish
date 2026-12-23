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


class RaceTestCase(APITransactionTestCase):
    """
    Gemeinsame Ausgangslage der Race-Tests: ein Spieler mit Armee, ein schon
    belegter und ein freier Server. _race spielt zwei gleichzeitige Anfragen:
    die erste in einem zweiten Thread, der eine Sperre haelt, die zweite
    ueber die API. APITransactionTestCase, weil der zweite Thread eine eigene
    Verbindung hat und nur bestaetigte Daten sieht.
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

    def _race(
        self,
        second_request: Callable[[], TestResponse],
        first_request: Callable[[threading.Event], None],
    ) -> TestResponse:
        locked: threading.Event = threading.Event()
        first: threading.Thread = threading.Thread(target=first_request, args=(locked,))
        first.start()
        self.assertTrue(locked.wait(timeout=5))
        response: TestResponse = second_request()
        first.join()
        return response


class MatchmakingRaceTests(RaceTestCase):
    """
    Zwei gleichzeitige Anfragen desselben Spielers, etwa ein Doppelklick:
    er darf nur in einem Spiel landen (siehe
    domain/games/matchmaking.lock_player_outside_games).

    Ein zweiter Thread spielt die erste Anfrage: er sperrt die Zeile des
    Spielers wie die View, wartet HOLD_SECONDS und legt dann ein Spiel mit
    ihm als Host auf first_server an (schon in setUp belegt, so wie es die
    erste Anfrage vorher getan haette). Die zweite Anfrage laeuft waehrenddessen ueber die API und muss auf
    die Sperre warten. APITransactionTestCase, weil der zweite Thread eine
    eigene Verbindung hat und nur bestaetigte Daten sieht.
    """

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
        response: TestResponse = self._race(self._create_game, self._first_request)

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT, response.data)
        self.assertEqual(list(Game.objects.values_list("name", flat=True)), ["erstes"])
        self.second_server.refresh_from_db()
        self.assertFalse(self.second_server.is_occupied)

    def test_beitreten_waehrend_erstellen_scheitert(self) -> None:
        response: TestResponse = self._race(self._join_open_game, self._first_request)

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT, response.data)
        open_game: Game = Game.objects.get(name="offen")
        self.assertIsNone(open_game.second_player_id)


class ArmyRaceTests(RaceTestCase):
    """
    Eine Armee aendern, waehrend ihr Spieler sie in der Lobby waehlt:
    entweder ist die Wahl zuerst da und das Aendern scheitert (409), oder
    das Aendern ist zuerst da und die Wahl rechnet mit den neuen Kosten
    (siehe domain/armies/usage.py). Beide
    sperren dafuer die Zeile der Armee.

    Der zweite Thread spielt jeweils die erste der beiden Anfragen und haelt
    die Sperre auf die Armee HOLD_SECONDS lang.
    """

    def setUp(self) -> None:
        super().setUp()
        host: Player = Player.objects.create(user=User.objects.create(username="host-user"))
        GameServer.objects.filter(pk=self.second_server.pk).update(is_occupied=True)
        self.open_game: Game = Game.objects.create(
            name="offen", password="geheim", server=self.second_server, host=host,
            points_limit=500, host_army=self._army_for(host),
        )

    def _hold_army(self, locked: threading.Event, work: Callable[[], None]) -> None:
        """Im zweiten Thread: die Armee sperren, warten, dann work() in derselben Transaktion."""
        try:
            with transaction.atomic():
                Army.objects.select_for_update().get(pk=self.army.pk)
                locked.set()
                time.sleep(HOLD_SECONDS)
                work()
        finally:
            connection.close()

    def _join_with_army(self) -> None:
        """Was GameJoinView nach der Sperre tut: die Armee ins Spiel setzen."""
        Game.objects.filter(pk=self.open_game.pk).update(second_player=self.player, second_player_army=self.army)

    def _make_army_expensive(self) -> None:
        """Was ein PUT nach der Sperre tun koennte: eine Einheit fuer 600 Punkte dazu."""
        unit: Unit = self.army.units.get()
        expensive: EntityProfile = EntityProfile.objects.create(
            unit_type=unit.unit_type, name="Teurer Spaeher", health=1, armor=2, toughness=3, strength=3,
            accuracy=3, equipment_slots=0, weapon_slots=0, cost=600,
        )
        UnitEntity.objects.create(unit=unit, position=1, profile=expensive)

    def _put_army(self) -> TestResponse:
        """Ein gueltiges PUT: dieselbe Einheit, nur ein neuer Name."""
        unit: Unit = self.army.units.get()
        entity: UnitEntity = unit.entities.get()
        return self.client.put(
            f"/api/client/armies/{self.army.id}/",
            {
                "name": "Umbenannt",
                "species_id": self.army.species_id,
                "units": [{"unit_type_id": unit.unit_type_id, "entities": [{"profile_id": entity.profile_id}]}],
            },
            format="json",
        )

    def _choose_army(self) -> TestResponse:
        return self.client.post("/api/client/game/army/", {"army_id": self.army.id}, format="json")

    def test_aendern_waehrend_beitreten_scheitert(self) -> None:
        response: TestResponse = self._race(
            self._put_army, lambda locked: self._hold_army(locked, self._join_with_army)
        )

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT, response.data)
        self.army.refresh_from_db()
        self.assertEqual(self.army.name, "Vorhut")

    def test_armee_waehlen_waehrend_aendern_rechnet_mit_neuen_kosten(self) -> None:
        Game.objects.filter(pk=self.open_game.pk).update(second_player=self.player)

        response: TestResponse = self._race(
            self._choose_army, lambda locked: self._hold_army(locked, self._make_army_expensive)
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST, response.data)
        self.assertIn("kostet 608 Punkte", response.data["detail"])
        self.open_game.refresh_from_db()
        self.assertIsNone(self.open_game.second_player_army_id)
