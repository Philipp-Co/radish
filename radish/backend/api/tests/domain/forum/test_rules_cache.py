from collections.abc import Callable

from api.domain.forum import numbered_entries, rules_intro
from api.models.forum import Consequence, NumberedEntry, Rule
from api.tests.page_cache_test_case import PageCacheTestCase


class RulesCacheTests(PageCacheTestCase):
    """Die Regelseite kommt aus dem Cache und zeigt trotzdem jede Aenderung sofort."""

    def test_listen_kommen_aus_dem_cache_und_zeigen_jede_aenderung(self) -> None:
        model: type[NumberedEntry]
        for model in (Rule, Consequence):
            with self.subTest(model=model.__name__):
                self._check_list(model)

    def _check_list(self, model: type[NumberedEntry]) -> None:
        entry_id: int = numbered_entries.create_entry(model, 1, "Freundlich bleiben", "Immer.")["id"]
        self.assert_cached(lambda: numbered_entries.all_entries(model))
        change: Callable[[], object]
        for change in (
            lambda: numbered_entries.create_entry(model, 2, "Kein Spam", "Einmal genuegt."),
            lambda: numbered_entries.update_entry(model, entry_id, 3, "Freundlich bleiben", "Auch danach."),
            lambda: numbered_entries.delete_entry(model, entry_id),
        ):
            self.assert_shows_change(lambda: numbered_entries.all_entries(model), change)

    def test_die_listen_haben_getrennte_eintraege(self) -> None:
        numbered_entries.create_entry(Rule, 1, "Freundlich bleiben", "Immer.")

        self.assertEqual(len(numbered_entries.all_entries(Rule)), 1)
        self.assertEqual(numbered_entries.all_entries(Consequence), [])

    def test_text_kommt_aus_dem_cache_und_zeigt_jede_aenderung(self) -> None:
        self.assert_cached(rules_intro.current_intro)
        self.assert_shows_change(rules_intro.current_intro, lambda: rules_intro.update_intro("Willkommen."))
