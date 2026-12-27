from django.test import TestCase

from api.domain.errors import Conflict, NotFound
from api.domain.forum import numbered_entries
from api.domain.forum.numbered_entries import NumberedEntryDocument
from api.models.forum import Consequence, NumberedEntry, Rule


class RuleTests(TestCase):
    """Die Ablaeufe einer Liste, hier der Regeln: Lesen, Anlegen, Ersetzen, Loeschen."""

    model: type[NumberedEntry] = Rule

    def setUp(self) -> None:
        self.second: NumberedEntryDocument = self._create(2, "Kein Spam", "Einmal genuegt.")
        self.first: NumberedEntryDocument = self._create(1, "Freundlich bleiben", "Auch nach einer Niederlage.")

    def _create(self, number: int, name: str, description: str) -> NumberedEntryDocument:
        return numbered_entries.create_entry(self.model, number, name, description)

    def _update(self, entry_id: int, number: int, name: str, description: str) -> NumberedEntryDocument:
        return numbered_entries.update_entry(self.model, entry_id, number, name, description)

    def _all(self) -> list[NumberedEntryDocument]:
        return numbered_entries.all_entries(self.model)

    def test_eintraege_stehen_nach_ihrer_nummer(self) -> None:
        self.assertEqual(self._all(), [self.first, self.second])

        moved: NumberedEntryDocument = self._update(self.first["id"], 7, "Freundlich bleiben", "Immer.")

        self.assertEqual(
            moved, {"id": self.first["id"], "number": 7, "name": "Freundlich bleiben", "description": "Immer."}
        )
        self.assertEqual(self._all(), [self.second, moved])

    def test_loeschen_laesst_die_anderen_nummern_stehen(self) -> None:
        numbered_entries.delete_entry(self.model, self.first["id"])

        self.assertEqual(self._all(), [self.second])

    def test_vergebene_nummer_und_vergebener_name_sind_konflikte_am_feld(self) -> None:
        second_id: int = self.second["id"]
        number: int
        name: str
        field: str
        for number, name, field in (
            (1, "Neu", "number"),
            (3, "Freundlich bleiben", "name"),
            (1, "Freundlich bleiben", "number"),
        ):
            with self.subTest(number=number, name=name):
                with self.assertRaises(Conflict) as created:
                    self._create(number, name, "Noch einmal.")
                with self.assertRaises(Conflict) as changed:
                    self._update(second_id, number, name, "Noch einmal.")
                self.assertEqual([created.exception.field, changed.exception.field], [field, field])

        self.assertEqual(self._all(), [self.first, self.second])

    def test_unbekannter_eintrag_ist_nicht_gefunden(self) -> None:
        self.model.objects.all().delete()

        with self.assertRaises(NotFound):
            self._update(self.first["id"], 1, "Freundlich bleiben", "Immer.")
        with self.assertRaises(NotFound):
            numbered_entries.delete_entry(self.model, self.first["id"])

        self.assertFalse(self.model.objects.exists())


class ConsequenceTests(RuleTests):
    """Dieselben Ablaeufe fuer die Konsequenzen, und dass sich die beiden Listen nicht stoeren."""

    model = Consequence

    def test_dieselbe_nummer_und_derselbe_name_gehen_in_beiden_listen(self) -> None:
        rule: NumberedEntryDocument = numbered_entries.create_entry(Rule, 1, "Freundlich bleiben", "Als Regel.")

        self.assertEqual(numbered_entries.all_entries(Rule), [rule])
        self.assertEqual(self._all(), [self.first, self.second])
