import threading
import time

from django.db import connection, transaction
from rest_framework import status

from api.domain.armies.draft import EntityDraft
from api.domain.armies.saving import create_army
from api.models import Army, EntityProfile, UnitType
from api.tests.helpers import ARMY_ADMIN_TOKEN, ArmyPayload, TestResponse, User, authenticate
from api.tests.interfaces.player.test_game_race import HOLD_SECONDS, RaceTestCase


class ArmyCatalogRaceTests(RaceTestCase):
    """
    Eine Armee speichern, waehrend ein Einheitentyp daraus geloescht wird, und
    umgekehrt: wer zuletzt fertig wird, bekommt 409 und keinen Serverfehler.

    Der zweite Thread ist jeweils zuerst dran und bestaetigt erst nach
    HOLD_SECONDS; bis dahin sieht die Anfrage nichts von seiner Aenderung.
    """

    def setUp(self) -> None:
        super().setUp()
        self.riders = UnitType.objects.create(
            species=self.army.species, name="Reiter", min_entities=1, max_entities=1, movement=9, sight_range=5
        )
        self.rider = EntityProfile.objects.create(
            unit_type=self.riders, name="Reiter", health=1, armor=2, toughness=3, strength=3, accuracy=3,
            equipment_slots=0, weapon_slots=0, cost=12,
        )

    def _delete_riders(self, locked: threading.Event) -> None:
        try:
            with transaction.atomic():
                self.riders.delete()
                locked.set()
                time.sleep(HOLD_SECONDS)
        finally:
            connection.close()

    def _save_riders(self, locked: threading.Event) -> None:
        try:
            with transaction.atomic():
                create_army(
                    self.player,
                    {
                        "name": "Reiterei",
                        "species": self.army.species,
                        "units": [{"unit_type": self.riders, "entities": [self._rider_draft()]}],
                    },
                )
                locked.set()
                time.sleep(HOLD_SECONDS)
        finally:
            connection.close()

    def _rider_draft(self) -> EntityDraft:
        return {
            "profile": self.rider, "weapons": [], "heavy_weapons": [], "super_heavy_weapons": [], "equipment": [],
        }

    def _riders_payload(self, name: str) -> ArmyPayload:
        return {
            "name": name,
            "species_id": self.army.species_id,
            "units": [{"unit_type_id": self.riders.id, "entities": [{"profile_id": self.rider.id}]}],
        }

    def test_anlegen_waehrend_ein_eintrag_verschwindet(self) -> None:
        payload: ArmyPayload = self._riders_payload("Reiterei")

        response: TestResponse = self._race(
            lambda: self.client.post("/api/client/armies/", payload, format="json"), self._delete_riders
        )

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT, response.data)
        self.assertFalse(Army.objects.filter(name="Reiterei").exists())

    def test_ersetzen_waehrend_ein_eintrag_verschwindet(self) -> None:
        payload: ArmyPayload = self._riders_payload("Umbenannt")

        response: TestResponse = self._race(
            lambda: self.client.put(f"/api/client/armies/{self.army.id}/", payload, format="json"),
            self._delete_riders,
        )

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT, response.data)
        self.army.refresh_from_db()
        self.assertEqual(self.army.name, "Vorhut")
        self.assertEqual(self.army.units.get().unit_type.name, "Spaeher")

    def test_loeschen_waehrend_gespeichert_wird(self) -> None:
        url: str = f"/api/armies/admin/catalog/unit-types/{self.riders.id}/"
        authenticate(self.client, User.objects.create(username="katalog-admin"), ARMY_ADMIN_TOKEN)

        response: TestResponse = self._race(lambda: self.client.delete(url), self._save_riders)

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT, response.data)
        self.assertEqual(Army.objects.get(name="Reiterei").units.count(), 1)
        self.assertEqual(self.client.delete(url).status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Army.objects.get(name="Reiterei").units.count(), 0)
