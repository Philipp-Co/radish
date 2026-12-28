from typing import Unpack

from rest_framework import status

from api.interfaces.player.serializers.army_write_serializer import ArmyWriteSerializer
from api.models import Army, Player, UnitType, Weapon
from api.tests.army_test_case import ArmyTestCase
from api.tests.helpers import (
    ARMY_ADMIN_TOKEN,
    PLAYER_TOKEN,
    ProfilePayload,
    SpeciesCatalogData,
    TestResponse,
    User,
    WeaponPayload,
    authenticate,
)


# Jede Testmethode zaehlt als oeffentliche Methode.
# pylint: disable-next=too-many-public-methods
class CatalogAdminTests(ArmyTestCase):
    """
    catalog_views: Katalog-Pflege nur mit "Admin-Armee"; auch verwendete Eintraege
    lassen sich aendern und loeschen. Was das Loeschen in den Armeen bewirkt,
    prueft domain/armies/test_catalog_removal.py.
    """

    def setUp(self) -> None:
        super().setUp()
        self.admin_user = User.objects.create(username="catalog-admin")
        authenticate(self.client, self.admin_user, ARMY_ADMIN_TOKEN)

    def weapon_payload(self, **overrides: Unpack[WeaponPayload]) -> WeaponPayload:
        payload: WeaponPayload = {
            "species_id": self.humans.id,
            "name": "Pistole",
            "weapon_class": "standard",
            "shots": 1,
            "strength": 3,
            "min_range": 0,
            "max_range": 12,
            "armor_penetration": 0,
            "cost": 1,
        }
        payload.update(overrides)
        return payload

    def put_weapon(self, weapon: Weapon, **overrides: Unpack[WeaponPayload]) -> TestResponse:
        payload: WeaponPayload = self.weapon_payload(
            name=weapon.name, weapon_class=weapon.weapon_class, shots=weapon.shots,
            strength=weapon.strength, min_range=weapon.min_range, max_range=weapon.max_range,
            armor_penetration=weapon.armor_penetration, cost=weapon.cost,
        )
        payload.update(overrides)
        return self.client.put(
            f"/api/armies/admin/catalog/weapons/{weapon.id}/", payload, format="json"
        )

    def use_catalog_in_army(self) -> Army:
        """Eine Armee mit Trupp, Gewehr, Medipack und Kanone -- alles in Verwendung."""
        player: Player = Player.objects.create(user=self.user)
        army: Army = Army.objects.create(player=player, name="Belegt", species=self.humans)
        serializer: ArmyWriteSerializer = ArmyWriteSerializer(
            army,
            data=self.army_payload(
                units=[self.squad_payload(heavy=[self.cannon.id])], name="Belegt"
            ),
            context={"player": player},
        )
        serializer.is_valid(raise_exception=True)
        return serializer.save()

    def test_player_role_is_not_sufficient(self) -> None:
        authenticate(self.client, self.user, PLAYER_TOKEN)

        self.assertEqual(
            self.client.get("/api/armies/admin/catalog/weapons/").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.post(
                "/api/armies/admin/catalog/weapons/", self.weapon_payload(), format="json"
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertFalse(Weapon.objects.filter(name="Pistole").exists())

    def test_create_species_and_reject_duplicate(self) -> None:
        response: TestResponse = self.client.post("/api/armies/admin/catalog/species/", {"name": "Orks"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        response = self.client.post("/api/armies/admin/catalog/species/", {"name": "Orks"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_unit_type_with_profiles(self) -> None:
        response: TestResponse = self.client.post(
            "/api/armies/admin/catalog/unit-types/",
            {"species_id": self.humans.id, "name": "Garde", "min_entities": 1,
             "max_entities": 5, "movement": 6, "sight_range": 4},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["profiles"], [])
        self.assertFalse(response.data["in_use"])
        unit_type_id: int = response.data["id"]

        response = self.client.post(
            "/api/armies/admin/catalog/profiles/",
            {"unit_type_id": unit_type_id, "name": "Gardist", "health": 1, "armor": 4, "toughness": 3,
             "strength": 3, "accuracy": 4, "equipment_slots": 1, "weapon_slots": 1, "cost": 12,
             "min_count": 1, "max_count": 5},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        response = self.client.get(f"/api/armies/admin/catalog/unit-types/{unit_type_id}/")
        self.assertEqual([p["name"] for p in response.data["profiles"]], ["Gardist"])

    def test_list_filters_by_species(self) -> None:
        response: TestResponse = self.client.get(f"/api/armies/admin/catalog/weapons/?species={self.aliens.id}")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([w["name"] for w in response.data["weapons"]], ["Strahler"])

    def test_search_by_name_ignores_case(self) -> None:
        response: TestResponse = self.client.get("/api/armies/admin/catalog/weapons/?search=GEW")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([w["name"] for w in response.data["weapons"]], ["Gewehr"])
        self.assertEqual(response.data["weapons"][0]["species_name"], "Menschen")

    def test_search_combines_with_species_filter(self) -> None:
        Weapon.objects.create(
            species=self.aliens, name="Gewehr der Fremden", shots=1, strength=3,
            max_range=24, armor_penetration=0, cost=1,
        )

        response: TestResponse = self.client.get(
            f"/api/armies/admin/catalog/weapons/?search=gewehr&species={self.aliens.id}"
        )

        self.assertEqual([w["name"] for w in response.data["weapons"]], ["Gewehr der Fremden"])

    def test_profiles_carry_context_and_filter_by_species(self) -> None:
        response: TestResponse = self.client.get(
            f"/api/armies/admin/catalog/profiles/?species={self.humans.id}&search=anf"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        profile: dict[str, object]
        [profile] = response.data["profiles"]
        self.assertEqual(profile["name"], "Anfuehrer")
        self.assertEqual(profile["unit_type_name"], "Trupp")
        self.assertEqual(profile["species_name"], "Menschen")

        response = self.client.get(f"/api/armies/admin/catalog/profiles/?species={self.aliens.id}")
        self.assertEqual(response.data["profiles"], [])

    def test_unit_type_list_query_count_is_constant(self) -> None:
        # Unit types, ihre Profile (samt Einheitentyp und Spezies) -- zwei
        # Abfragen, egal wie viele Typen und Profile es gibt.
        with self.assertNumQueries(2):
            response: TestResponse = self.client.get("/api/armies/admin/catalog/unit-types/")

        self.assertEqual(len(response.data["unit_types"]), 3)

    def test_weapon_min_range_above_max_range(self) -> None:
        response: TestResponse = self.client.post(
            "/api/armies/admin/catalog/weapons/",
            self.weapon_payload(min_range=20, max_range=12),
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("min_range", response.data)

    def test_weapon_min_range_defaults_to_zero(self) -> None:
        payload: WeaponPayload = self.weapon_payload()
        del payload["min_range"]

        response: TestResponse = self.client.post("/api/armies/admin/catalog/weapons/", payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertEqual(response.data["min_range"], 0)

    def test_weapon_requires_preparation_defaults_to_false(self) -> None:
        payload: WeaponPayload = self.weapon_payload()

        response: TestResponse = self.client.post("/api/armies/admin/catalog/weapons/", payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertFalse(response.data["requires_preparation"])

    def test_weapon_can_require_preparation(self) -> None:
        response: TestResponse = self.client.post(
            "/api/armies/admin/catalog/weapons/",
            self.weapon_payload(requires_preparation=True),
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertTrue(response.data["requires_preparation"])
        self.assertTrue(Weapon.objects.get(pk=response.data["id"]).requires_preparation)

    def test_weapon_indirect_fire_defaults_to_false(self) -> None:
        payload: WeaponPayload = self.weapon_payload()

        response: TestResponse = self.client.post("/api/armies/admin/catalog/weapons/", payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertFalse(response.data["indirect_fire"])

    def test_weapon_can_fire_indirectly(self) -> None:
        response: TestResponse = self.client.post(
            "/api/armies/admin/catalog/weapons/",
            self.weapon_payload(indirect_fire=True),
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertTrue(response.data["indirect_fire"])
        self.assertTrue(Weapon.objects.get(pk=response.data["id"]).indirect_fire)

    def test_unknown_weapon_class_is_rejected(self) -> None:
        response: TestResponse = self.client.post(
            "/api/armies/admin/catalog/weapons/",
            self.weapon_payload(weapon_class="ultra"),
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_filter_weapons_by_class(self) -> None:
        response: TestResponse = self.client.get("/api/armies/admin/catalog/weapons/?weapon_class=super_heavy")

        self.assertEqual([w["name"] for w in response.data["weapons"]], ["Kampfgeschuetz"])

    def test_invalid_filter_is_rejected(self) -> None:
        response: TestResponse = self.client.get("/api/armies/admin/catalog/weapons/?species=abc")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_duplicate_weapon_name_within_species(self) -> None:
        response: TestResponse = self.client.post(
            "/api/armies/admin/catalog/weapons/", self.weapon_payload(name="Gewehr"), format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        response = self.client.post(
            "/api/armies/admin/catalog/weapons/",
            self.weapon_payload(name="Gewehr", species_id=self.aliens.id),
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_species_of_entry_cannot_change(self) -> None:
        response: TestResponse = self.put_weapon(self.rifle, species_id=self.aliens.id)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.rifle.refresh_from_db()
        self.assertEqual(self.rifle.species, self.humans)

    def test_used_weapon_can_be_changed(self) -> None:
        self.use_catalog_in_army()

        response: TestResponse = self.put_weapon(self.rifle, cost=4, strength=5, name="Sturmgewehr")

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertTrue(response.data["in_use"])
        self.assertEqual(response.data["cost"], 4)

    def test_heavy_weapon_on_unit_counts_as_used(self) -> None:
        self.use_catalog_in_army()

        response: TestResponse = self.client.get(f"/api/armies/admin/catalog/weapons/{self.cannon.id}/")

        self.assertTrue(response.data["in_use"])

    def test_unused_weapon_can_change_structure(self) -> None:
        response: TestResponse = self.put_weapon(self.rifle, weapon_class="super_heavy")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.data["in_use"])

    def test_verwendete_eintraege_lassen_sich_loeschen(self) -> None:
        self.use_catalog_in_army()

        url: str
        for url in [
            f"/api/armies/admin/catalog/weapons/{self.rifle.id}/",
            f"/api/armies/admin/catalog/equipment/{self.medkit.id}/",
            f"/api/armies/admin/catalog/profiles/{self.leader.id}/",
            f"/api/armies/admin/catalog/unit-types/{self.squad.id}/",
            f"/api/armies/admin/catalog/species/{self.humans.id}/",
        ]:
            response: TestResponse = self.client.delete(url)
            self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT, url)
            self.assertEqual(self.client.get(url).status_code, status.HTTP_404_NOT_FOUND, url)

    def test_vorschau_nennt_die_folgen_des_loeschens(self) -> None:
        self.use_catalog_in_army()
        used: dict[str, object] = {"armies": 1, "players": 1, "games": 0, "opened_entries": []}

        path: str
        for path in [
            f"weapons/{self.rifle.id}", f"equipment/{self.medkit.id}", f"profiles/{self.leader.id}",
            f"unit-types/{self.squad.id}", f"species/{self.humans.id}",
        ]:
            response: TestResponse = self.client.get(f"/api/armies/admin/catalog/{path}/removal-impact/")
            self.assertEqual(response.status_code, status.HTTP_200_OK, path)
            self.assertEqual(response.json(), used, path)

        self.assertEqual(
            self.client.get("/api/armies/admin/catalog/weapons/999999/removal-impact/").status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_delete_unused_entry(self) -> None:
        response: TestResponse = self.client.delete(f"/api/armies/admin/catalog/weapons/{self.alien_weapon.id}/")

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Weapon.objects.filter(pk=self.alien_weapon.pk).exists())

    def test_spezies_verschwindet_samt_ihren_eintraegen(self) -> None:
        response: TestResponse = self.client.delete(f"/api/armies/admin/catalog/species/{self.aliens.id}/")

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Weapon.objects.filter(pk=self.alien_weapon.pk).exists())

    def test_used_unit_type_can_be_changed(self) -> None:
        self.use_catalog_in_army()

        response: TestResponse = self.client.put(
            f"/api/armies/admin/catalog/unit-types/{self.squad.id}/",
            {"species_id": self.humans.id, "name": "Grosser Trupp", "min_entities": 2,
             "max_entities": 10, "max_heavy_weapons": 2, "movement": 5, "sight_range": 4},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertTrue(response.data["in_use"])
        self.assertTrue(all(p["in_use"] for p in response.data["profiles"]))
        self.assertEqual(response.data["max_heavy_weapons"], 2)

    def test_unit_type_min_above_max(self) -> None:
        response: TestResponse = self.client.post(
            "/api/armies/admin/catalog/unit-types/",
            {"species_id": self.humans.id, "name": "Kaputt", "min_entities": 5, "max_entities": 2,
             "movement": 6, "sight_range": 4},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_unit_type_rejects_more_than_ten_entities(self) -> None:
        response: TestResponse = self.client.post(
            "/api/armies/admin/catalog/unit-types/",
            {"species_id": self.humans.id, "name": "Horde", "max_entities": 11, "movement": 6,
             "sight_range": 4},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def profile_payload(self, **overrides: Unpack[ProfilePayload]) -> ProfilePayload:
        payload: ProfilePayload = {"unit_type_id": self.squad.id, "name": "Sanitaeter", "health": 1,
                   "armor": 3, "toughness": 3, "strength": 3, "accuracy": 4, "equipment_slots": 2,
                   "weapon_slots": 1,
                   "cost": 15, "min_count": 0, "max_count": 1}
        payload.update(overrides)
        return payload

    def test_profile_requires_accuracy(self) -> None:
        payload: ProfilePayload = self.profile_payload()
        del payload["accuracy"]

        response: TestResponse = self.client.post("/api/armies/admin/catalog/profiles/", payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("accuracy", response.data)

    def test_profile_requires_toughness(self) -> None:
        payload: ProfilePayload = self.profile_payload()
        del payload["toughness"]

        response: TestResponse = self.client.post("/api/armies/admin/catalog/profiles/", payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("toughness", response.data)

    def test_profile_min_above_max(self) -> None:
        response: TestResponse = self.client.post(
            "/api/armies/admin/catalog/profiles/",
            self.profile_payload(min_count=2, max_count=1),
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_profile_minimums_must_fit_unit_type(self) -> None:
        # Soldat 1 + Anfuehrer 1 + 9 > max_entities 10.
        response: TestResponse = self.client.post(
            "/api/armies/admin/catalog/profiles/",
            self.profile_payload(min_count=9, max_count=9),
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_new_required_profile_on_used_unit_type(self) -> None:
        self.use_catalog_in_army()

        response: TestResponse = self.client.post(
            "/api/armies/admin/catalog/profiles/", self.profile_payload(min_count=1), format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertTrue(response.data["in_use"])

    def test_unit_type_can_capture_objectives(self) -> None:
        url: str = "/api/armies/admin/catalog/unit-types/"
        payload: dict[str, int | str] = {"species_id": self.humans.id, "name": "Besatzer", "min_entities": 1,
                   "max_entities": 5, "movement": 6, "sight_range": 4}

        response: TestResponse = self.client.post(url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertFalse(response.data["can_capture_objectives"])

        response = self.client.put(
            f"{url}{response.data['id']}/",
            dict(payload, can_capture_objectives=True),
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertTrue(response.data["can_capture_objectives"])

    def test_unit_type_requires_movement(self) -> None:
        response: TestResponse = self.client.post(
            "/api/armies/admin/catalog/unit-types/",
            {"species_id": self.humans.id, "name": "Ohne", "min_entities": 1, "max_entities": 3},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("movement", response.data)

    def test_unit_type_requires_sight_range(self) -> None:
        response: TestResponse = self.client.post(
            "/api/armies/admin/catalog/unit-types/",
            {"species_id": self.humans.id, "name": "Ohne", "min_entities": 1, "max_entities": 3,
             "movement": 6},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("sight_range", response.data)

    def test_unit_type_sight_range_fits_a_byte(self) -> None:
        # Im Spiel ist die Sichtweite ein Byte (RAD_Unit_t.sight_range): 255
        # geht noch, 256 nimmt schon der Katalog nicht an.
        url: str = "/api/armies/admin/catalog/unit-types/"
        payload: dict[str, int | str] = {"species_id": self.humans.id, "name": "Weitblick", "min_entities": 1,
                   "max_entities": 3, "movement": 6}

        response: TestResponse = self.client.post(url, dict(payload, sight_range=256), format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("sight_range", response.data)

        response = self.client.post(url, dict(payload, sight_range=255), format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertEqual(response.data["sight_range"], 255)

    def test_unit_limits_default_to_none(self) -> None:
        response: TestResponse = self.client.post(
            "/api/armies/admin/catalog/unit-types/",
            {"species_id": self.humans.id, "name": "Neu", "min_entities": 1, "max_entities": 3,
             "movement": 6, "sight_range": 4},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertIsNone(response.data["max_heavy_weapons"])
        self.assertIsNone(response.data["max_super_heavy_weapons"])

    def test_catalog_changes_reach_player_catalog(self) -> None:
        self.client.post(
            "/api/armies/admin/catalog/equipment/",
            {"species_id": self.humans.id, "name": "Granate", "cost": 2},
            format="json",
        )
        authenticate(self.client, self.user, PLAYER_TOKEN)

        response: TestResponse = self.client.get("/api/client/catalog/")

        humans: SpeciesCatalogData = next(s for s in response.data["species"] if s["name"] == "Menschen")
        self.assertIn("Granate", [e["name"] for e in humans["equipment"]])

    def test_unit_type_name_fits_the_game(self) -> None:
        # Das Spiel legt den Namen in 32 Bytes samt Null (RAD_UNIT_NAME_MAX):
        # 31 Bytes gehen, 32 nicht -- und ein Umlaut zaehlt doppelt.
        url: str = "/api/armies/admin/catalog/unit-types/"
        payload: dict[str, int | str] = {"species_id": self.humans.id, "min_entities": 1,
                                         "max_entities": 3, "movement": 6, "sight_range": 4}

        response: TestResponse = self.client.post(url, dict(payload, name="T" * 31), format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)

        response = self.client.post(url, dict(payload, name="T" * 32), format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("name", response.data)

        # 16 Zeichen, aber 32 Bytes.
        response = self.client.post(url, dict(payload, name="Ä" * 16), format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("name", response.data)

    def test_profile_name_fits_the_game(self) -> None:
        response: TestResponse = self.client.post(
            "/api/armies/admin/catalog/profiles/", self.profile_payload(name="Ü" * 16), format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("name", response.data)

    def test_weapon_name_fits_the_game(self) -> None:
        response: TestResponse = self.client.post(
            "/api/armies/admin/catalog/weapons/", self.weapon_payload(name="W" * 32), format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("name", response.data)

    def test_profile_weapon_slots_fit_the_game(self) -> None:
        # Alle Klassen zusammen hoechstens 4 (RAD_UNIT_MAX_WEAPONS).
        url: str = "/api/armies/admin/catalog/profiles/"
        response: TestResponse = self.client.post(
            url, self.profile_payload(weapon_slots=2, heavy_weapon_slots=2, super_heavy_weapon_slots=1),
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Waffenslots", str(response.data))

        response = self.client.post(
            url, self.profile_payload(weapon_slots=2, heavy_weapon_slots=1, super_heavy_weapon_slots=1),
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)

    def test_profile_weapon_slots_checked_on_partial_update(self) -> None:
        # Bei PATCH zaehlen die gespeicherten Slots mit: Anfuehrer hat 1 + 1 + 1.
        response: TestResponse = self.client.patch(
            f"/api/armies/admin/catalog/profiles/{self.leader.id}/", {"weapon_slots": 3}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Waffenslots", str(response.data))

    def test_unit_type_sprite(self) -> None:
        # Ohne Angabe leer -- dann zeichnet der Client ein Rechteck.
        url: str = "/api/armies/admin/catalog/unit-types/"
        payload: dict[str, int | str] = {"species_id": self.humans.id, "name": "Panzer", "min_entities": 1,
                                         "max_entities": 1, "movement": 5, "sight_range": 8}
        response: TestResponse = self.client.post(url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertEqual(response.data["sprite"], "")

        # Nachtraeglich gesetzt, und auch fuer Spieler sichtbar.
        response = self.client.patch(f"{url}{response.data['id']}/", {"sprite": "heavy_tank"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(UnitType.objects.get(name="Panzer").sprite, "heavy_tank")

    def test_unit_type_sprite_must_be_a_folder_name(self) -> None:
        # Nur [a-z0-9_], hoechstens 31 Zeichen: der Schluessel wird zum Pfad
        # assets/units/<schluessel>/ und im Spiel in 32 Bytes abgelegt.
        url: str = "/api/armies/admin/catalog/unit-types/"
        payload: dict[str, int | str] = {"species_id": self.humans.id, "min_entities": 1,
                                         "max_entities": 1, "movement": 5, "sight_range": 8}
        for number, sprite in enumerate(["Heavy_Tank", "heavy-tank", "../tiles", "heavy tank", "s" * 32]):
            with self.subTest(sprite=sprite):
                response: TestResponse = self.client.post(
                    url, dict(payload, name=f"Typ {number}", sprite=sprite), format="json"
                )
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn("sprite", response.data)

        response = self.client.post(url, dict(payload, name="Grenze", sprite="s" * 31), format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
