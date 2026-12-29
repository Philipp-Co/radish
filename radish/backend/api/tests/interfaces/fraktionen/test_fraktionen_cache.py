from collections.abc import Callable
from unittest import mock

from rest_framework import status
from rest_framework.test import APIClient

from api.interfaces.fraktionen import presentation
from api.tests.army_test_case import ArmyTestCase
from api.tests.helpers import ADMIN_TOKEN, ARMY_ADMIN_TOKEN, User, authenticate
from api.tests.page_cache_test_case import PageCacheTestCase

FACTIONS_URL: str = "/api/fraktionen/factions/"
CATALOG_URL: str = "/api/armies/admin/catalog/"


class FraktionenCacheTests(PageCacheTestCase, ArmyTestCase):
    """Die Fraktionen kommen aus dem Cache, zeigen jede Aenderung am Armeekatalog und bleiben hinter der Rolle."""

    def setUp(self) -> None:
        super().setUp()
        self.army_admin: APIClient = APIClient()
        authenticate(self.army_admin, User.objects.create(username="armee-admin"), ARMY_ADMIN_TOKEN)

    def test_aenderungen_am_katalog_sind_sofort_zu_sehen(self) -> None:
        squad_url: str = f"{CATALOG_URL}unit-types/{self.squad.pk}/"
        equipment: dict[str, object] = {"species_id": self.humans.pk, "name": "Fernglas", "cost": 1}
        change: Callable[[], object]
        for change in (
            lambda: self.army_admin.post(f"{CATALOG_URL}equipment/", equipment, format="json"),
            lambda: self.army_admin.patch(squad_url, {"movement": 9}, format="json"),
            lambda: self.army_admin.delete(squad_url),
        ):
            self.assert_shows_change(lambda: presentation.faction_page("Menschen"), change)

    def test_neue_und_geloeschte_spezies_stehen_sofort_in_der_liste(self) -> None:
        aliens_url: str = f"{CATALOG_URL}species/{self.aliens.pk}/"

        self.assert_shows_change(
            presentation.faction_list,
            lambda: self.army_admin.post(f"{CATALOG_URL}species/", {"name": "Zwerge"}, format="json"),
        )
        self.assert_shows_change(presentation.faction_list, lambda: self.army_admin.delete(aliens_url))

    def test_gefuellter_cache_umgeht_die_rolle_nicht(self) -> None:
        radish_admin: APIClient = APIClient()
        authenticate(radish_admin, User.objects.create(username="radish-admin"), ADMIN_TOKEN)

        self.assert_cached(
            lambda: [self.client.get(FACTIONS_URL).json(), self.client.get(f"{FACTIONS_URL}Menschen/").json()]
        )
        url: str
        for url in (FACTIONS_URL, f"{FACTIONS_URL}Menschen/"):
            with self.subTest(url=url):
                self.assertEqual(radish_admin.get(url).status_code, status.HTTP_403_FORBIDDEN)
                self.assertEqual(APIClient().get(url).status_code, status.HTTP_401_UNAUTHORIZED)

    def test_erfundene_namen_kommen_nicht_in_den_cache(self) -> None:
        with mock.patch("django.core.cache.backends.locmem.LocMemCache.set") as stored:
            response_code: int = self.client.get(f"{FACTIONS_URL}Zwerge/").status_code

        self.assertEqual(response_code, status.HTTP_404_NOT_FOUND)
        stored.assert_not_called()
