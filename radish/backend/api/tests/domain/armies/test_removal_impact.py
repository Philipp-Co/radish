from api.domain.armies.catalog_removal import remove_entry, removal_impact
from api.models import Equipment, Player, Weapon
from api.tests.game_test_case import GameTestCase
from api.tests.helpers import User


class RemovalImpactTests(GameTestCase):
    """Was die Vorschau vor dem Loeschen nennt: Betroffene und Eintraege, die danach jeder tragen darf."""

    def test_zaehlt_armeen_spieler_und_spiele_je_einmal(self) -> None:
        guest: Player = Player.objects.create(user=User.objects.create(username="gast"))
        self.army_for(self.player, "Zweite Kompanie", [self.squad_payload(soldiers=3), self.squad_payload()])
        self.army_for(guest)
        self.create_game()

        self.assertEqual(
            removal_impact(self.rifle), {"armies": 3, "players": 2, "games": 1, "opened_entries": []}
        )
        self.assertEqual(
            removal_impact(self.truck_type), {"armies": 0, "players": 0, "games": 0, "opened_entries": []}
        )

    def test_nennt_nur_was_seinen_letzten_traeger_verliert(self) -> None:
        # Nur der Trupp bzw. sein Anfuehrer duerfen sie tragen.
        self.cannon.unit_types.add(self.squad)
        self.medkit.profiles.add(self.leader)
        # Einer der Traeger bleibt.
        self.rifle.unit_types.add(self.squad)
        self.rifle.profiles.add(self.scout)

        self.assertEqual(removal_impact(self.squad)["opened_entries"], ["Kanone", "Medipack"])
        self.assertEqual(removal_impact(self.leader)["opened_entries"], ["Medipack"])
        self.assertEqual(removal_impact(self.humans)["opened_entries"], [])

        remove_entry(self.squad)
        self.assertTrue(Weapon.objects.get(pk=self.cannon.pk).allows(self.truck))
        self.assertTrue(Equipment.objects.get(pk=self.medkit.pk).allows(self.truck))
        self.assertFalse(Weapon.objects.get(pk=self.rifle.pk).allows(self.truck))
