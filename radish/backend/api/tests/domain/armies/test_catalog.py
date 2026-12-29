from api.domain.armies.catalog import SpeciesDocument, UnitTypeDocument, species_catalog, species_names
from api.domain.errors import NotFound
from api.models import EntityProfile, Equipment, UnitType, Weapon
from api.tests.army_test_case import ArmyTestCase
from api.tests.helpers import find_by


class SpeciesCatalogTests(ArmyTestCase):
    """Der Katalog einer Spezies als Dokument, und welche Einheit was tragen kann."""

    def _unit(self, unit_type: UnitType) -> UnitTypeDocument:
        return find_by(species_catalog("Menschen")["unit_types"], id=unit_type.pk)

    def _weapon(self, name: str, weapon_class: str = "standard") -> Weapon:
        return Weapon.objects.create(
            species=self.humans, name=name, weapon_class=weapon_class, shots=1, strength=1, max_range=1,
            armor_penetration=0, cost=1,
        )

    def test_enthaelt_nur_die_eintraege_der_spezies(self) -> None:
        humans: SpeciesDocument = species_catalog("Menschen")

        self.assertEqual(species_names(), ["Fremde", "Menschen"])
        self.assertEqual([entry["name"] for entry in humans["unit_types"]], ["Spaeher", "Transporter", "Trupp"])
        self.assertEqual([entry["name"] for entry in humans["weapons"]], ["Gewehr", "Kampfgeschuetz", "Kanone"])
        self.assertEqual([entry["name"] for entry in humans["equipment"]], ["Medipack"])
        self.assertEqual([entry["name"] for entry in self._unit(self.squad)["profiles"]], ["Soldat", "Anfuehrer"])

    def test_unbekannte_spezies(self) -> None:
        name: str
        for name in ("Zwerge", "menschen"):
            with self.subTest(name=name), self.assertRaises(NotFound):
                species_catalog(name)

    def test_ohne_einschraenkung_entscheiden_die_slots(self) -> None:
        # Im Trupp hat nur der Anfuehrer Slots fuer schwere und super-schwere Waffen.
        self.assertCountEqual(
            self._unit(self.squad)["weapon_ids"], [self.rifle.pk, self.cannon.pk, self.battle_cannon.pk]
        )
        self.assertEqual(self._unit(self.squad)["equipment_ids"], [self.medkit.pk])
        self.assertEqual(self._unit(self.scout_team)["weapon_ids"], [self.rifle.pk])
        self.assertEqual(self._unit(self.scout_team)["equipment_ids"], [])
        self.assertEqual(self._unit(self.truck_type)["weapon_ids"], [])

    def test_einschraenkung_auf_typ_oder_profil(self) -> None:
        for_scouts: Weapon = self._weapon("Karabiner")
        for_scouts.unit_types.add(self.scout_team)
        for_leaders: Equipment = Equipment.objects.create(species=self.humans, name="Fernglas", cost=1)
        for_leaders.profiles.add(self.leader)

        self.assertIn(for_scouts.pk, self._unit(self.scout_team)["weapon_ids"])
        self.assertNotIn(for_scouts.pk, self._unit(self.squad)["weapon_ids"])
        self.assertIn(for_leaders.pk, self._unit(self.squad)["equipment_ids"])

    def test_erlaubnis_und_slot_muss_dasselbe_profil_haben(self) -> None:
        # Erlaubt ist sie dem Soldaten, den Slot dafuer hat nur der Anfuehrer.
        mortar: Weapon = self._weapon("Moerser", "heavy")
        mortar.profiles.add(self.soldier)

        self.assertNotIn(mortar.pk, self._unit(self.squad)["weapon_ids"])

    def test_hoechstzahl_null_schliesst_eine_waffenklasse_aus(self) -> None:
        self.squad.max_heavy_weapons = 0
        self.squad.max_super_heavy_weapons = 1
        self.squad.save()

        self.assertCountEqual(self._unit(self.squad)["weapon_ids"], [self.rifle.pk, self.battle_cannon.pk])

    def test_abfragen_wachsen_nicht_mit_dem_katalog(self) -> None:
        number: int
        for number in range(3):
            unit_type: UnitType = UnitType.objects.create(
                species=self.humans, name=f"Typ {number}", movement=1, sight_range=1
            )
            EntityProfile.objects.create(
                unit_type=unit_type, name="P", health=1, armor=1, toughness=1, strength=1, accuracy=1,
                equipment_slots=1, weapon_slots=1, cost=1,
            )
            self._weapon(f"Waffe {number}").profiles.add(self.soldier)

        # Spezies, Typen, Profile, dazu Waffen und Ausruestung mit je zwei Listen von Traegern.
        with self.assertNumQueries(9):
            species_catalog("Menschen")
