from api.domain.armies.catalog_removal import remove_entry
from api.domain.errors import Conflict
from api.models import (
    Army,
    Equipment,
    Species,
    Unit,
    UnitEntity,
    UnitEntityEquipment,
    UnitEntityWeapon,
    UnitType,
    Weapon,
)
from api.tests.game_test_case import GameTestCase
from api.tests.helpers import UnitPayload


class CatalogRemovalTests(GameTestCase):
    """
    Was ein geloeschter Katalogeintrag aus den Armeen mitnimmt und was bleibt.
    self.army hat einen Trupp aus Anfuehrer und Soldat, beide mit Gewehren, der
    Anfuehrer mit Medipack; dazu kommt je Test, was er braucht.
    """

    def scout_unit(self) -> UnitPayload:
        """Eine Einheit nur aus einem Spaeher mit Gewehr."""
        return {
            "unit_type_id": self.scout_team.id,
            "entities": [{"profile_id": self.scout.id, "weapon_ids": [self.rifle.id]}],
        }

    def test_waffe_und_ausruestung_verschwinden_die_entitaeten_bleiben(self) -> None:
        cannon_army: Army = self.army_for(
            self.player, "Mit Kanone", [self.squad_payload(heavy=[self.cannon.id])]
        )

        remove_entry(self.rifle)
        remove_entry(self.medkit)

        self.assertEqual(UnitEntity.objects.count(), 4)
        self.assertEqual(UnitEntityEquipment.objects.count(), 0)
        self.assertEqual(UnitEntityWeapon.objects.get().entity.unit.army, cannon_army)
        # Anfuehrer 20 + Soldat 10 + Kanone 15.
        self.assertEqual(cannon_army.total_cost(), 45)

    def test_profil_nimmt_seine_entitaeten_und_leere_einheiten_mit(self) -> None:
        mixed: Army = self.army_for(self.player, "Gemischt", [self.scout_unit(), self.squad_payload()])

        remove_entry(self.scout)
        remove_entry(self.leader)

        unit: Unit = mixed.units.get()
        self.assertEqual(unit.unit_type, self.squad)
        self.assertEqual(unit.entities.get().profile, self.soldier)
        self.assertEqual(self.army.units.get().entities.count(), 1)

    def test_einheitentyp_nimmt_seine_einheiten_mit(self) -> None:
        mixed: Army = self.army_for(self.player, "Gemischt", [self.scout_unit(), self.squad_payload()])

        remove_entry(self.squad)

        self.assertEqual(mixed.units.get().unit_type, self.scout_team)
        self.assertFalse(self.army.units.exists())
        self.assertFalse(UnitType.objects.filter(name="Trupp").exists())

    def test_spezies_nimmt_armeen_und_eintraege_mit(self) -> None:
        alien_army: Army = Army.objects.create(player=self.player, name="Fremde", species=self.aliens)

        remove_entry(self.humans)

        self.assertEqual(Army.objects.get(), alien_army)
        self.assertEqual(Species.objects.get(), self.aliens)
        self.assertEqual(Weapon.objects.get(), self.alien_weapon)
        self.assertFalse(Equipment.objects.exists())
        self.assertFalse(UnitType.objects.exists())

    def test_spezies_mit_armee_im_spiel_bleibt_ganz(self) -> None:
        self.create_game()

        with self.assertRaises(Conflict):
            remove_entry(self.humans)

        self.assertTrue(Species.objects.filter(name="Menschen").exists())
        self.assertEqual(self.army.units.get().entities.count(), 2)
        self.assertTrue(Weapon.objects.filter(pk=self.rifle.pk).exists())
