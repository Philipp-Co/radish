from rest_framework import status

from api.domain.social.friends import MAX_FRIENDS
from api.models import Player
from api.models.social import FriendRequest, Relationship
from api.models.social import User as SocialUser
from api.tests.helpers import TestResponse
from api.tests.social_test_case import SocialTestCase

EMPTY: dict[str, list[str]] = {"friends": [], "incoming": [], "outgoing": [], "ignored": []}


class FriendTests(SocialTestCase):
    """Freundschaften entstehen erst mit Zustimmung und enden fuer beide zugleich."""

    def test_anfrage_wird_mit_der_bestaetigung_zur_freundschaft(self) -> None:
        response: TestResponse = self.befriend(self.as_anna, self.bert)

        self.assertEqual((response.status_code, response.data), (status.HTTP_200_OK, {"status": "requested"}))
        self.assertEqual(self.names(self.as_anna), {**EMPTY, "outgoing": ["bert"]})
        self.assertEqual(self.names(self.as_bert), {**EMPTY, "incoming": ["anna"]})

        response = self.befriend(self.as_bert, self.anna)

        self.assertEqual(response.data, {"status": "friends"})
        self.assertEqual(self.names(self.as_anna), {**EMPTY, "friends": ["bert"]})
        self.assertEqual(self.names(self.as_bert), {**EMPTY, "friends": ["anna"]})
        self.assertFalse(FriendRequest.objects.exists())

    def test_wiederholen_aendert_nichts(self) -> None:
        self.befriend(self.as_anna, self.bert)
        self.assertEqual(self.befriend(self.as_anna, self.bert).data, {"status": "requested"})
        self.assertEqual(FriendRequest.objects.count(), 1)

        self.befriend(self.as_bert, self.anna)
        self.assertEqual(self.befriend(self.as_anna, self.bert).data, {"status": "friends"})
        self.assertEqual(Relationship.objects.count(), 2)

    def test_loeschen_loest_lehnt_ab_und_zieht_zurueck(self) -> None:
        # Wer hat vorher angefragt bzw. bestaetigt, bevor anna loescht?
        steps: list[tuple[str, list[bool]]] = [
            ("zurueckziehen", [True]), ("ablehnen", [False]), ("loesen", [True, False]), ("nichts da", []),
        ]
        label: str
        by_anna: list[bool]
        for label, by_anna in steps:
            with self.subTest(label):
                for anna_acts in by_anna:
                    self.befriend(*((self.as_anna, self.bert) if anna_acts else (self.as_bert, self.anna)))

                response: TestResponse = self.as_anna.delete(f"/api/client/friends/{self.bert.identifier}/")

                self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
                self.assertEqual(self.names(self.as_anna), EMPTY)
                self.assertEqual(self.names(self.as_bert), EMPTY)

    def _give_friends(self, player: Player, count: int) -> None:
        """Traegt dem Spieler Freunde ein, die es nur in social gibt."""
        friend_ids: range = range(10**9, 10**9 + count)
        SocialUser.objects.bulk_create([SocialUser(id=pk) for pk in (player.id, *friend_ids)], ignore_conflicts=True)
        Relationship.objects.bulk_create(
            [Relationship(user_id=player.id, other_id=pk) for pk in friend_ids]
            + [Relationship(user_id=pk, other_id=player.id) for pk in friend_ids]
        )

    def test_hoechstens_100_freunde(self) -> None:
        self.assertEqual(MAX_FRIENDS, 100)
        self._give_friends(self.anna, MAX_FRIENDS - 1)
        self.befriend(self.as_bert, self.anna)
        self.assertEqual(self.befriend(self.as_anna, self.bert).data, {"status": "friends"})

        # Anna ist voll: weder fragt sie jemanden an noch wird sie angefragt.
        carl: Player = self.create_player("carl")
        by_anna: TestResponse = self.befriend(self.as_anna, carl)
        by_carl: TestResponse = self.befriend(self.client_for(carl), self.anna)

        self.assertEqual(by_anna.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(by_anna.data, {"detail": "Du hast schon 100 Freunde, mehr sind nicht möglich."})
        self.assertEqual(by_carl.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(by_carl.data, {"detail": "Dieser Spieler hat schon 100 Freunde, mehr sind nicht möglich."})
        # Eine bestehende Freundschaft laesst sich weiter gefahrlos wiederholen.
        self.assertEqual(self.befriend(self.as_anna, self.bert).data, {"status": "friends"})

    def test_annahme_scheitert_an_der_grenze_und_laesst_die_anfrage_stehen(self) -> None:
        self.befriend(self.as_bert, self.anna)
        self._give_friends(self.anna, MAX_FRIENDS)

        self.assertEqual(self.befriend(self.as_anna, self.bert).status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(FriendRequest.objects.count(), 1)

        # Wer einen Freund entfernt, hat wieder Platz.
        Relationship.objects.filter(user_id=10**9).delete()
        Relationship.objects.filter(other_id=10**9).delete()
        self.assertEqual(self.befriend(self.as_anna, self.bert).data, {"status": "friends"})

    def test_ungueltige_ziele(self) -> None:
        self.assertEqual(self.befriend(self.as_anna, self.anna).status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(self.as_anna.post("/api/client/friends/gibtsnet/").status_code, status.HTTP_404_NOT_FOUND)
        self.assertFalse(FriendRequest.objects.exists())

    def test_liste_nennt_nur_kennung_und_name_mit_fester_zahl_von_abfragen(self) -> None:
        name: str
        for name in ("dora", "carl"):
            other: Player = self.create_player(name)
            self.befriend(self.as_anna, other)
            self.befriend(self.client_for(other), self.anna)

        response: TestResponse
        # Player des Tokens, Beziehungen, Anfragen, Namen.
        with self.assertNumQueries(4):
            response = self.as_anna.get("/api/client/friends/")

        self.assertEqual([entry["name"] for entry in response.data["friends"]], ["carl", "dora"])
        self.assertEqual(set(response.data["friends"][0]), {"identifier", "name"})
