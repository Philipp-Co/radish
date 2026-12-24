from rest_framework import status

from api.models.social import FriendRequest
from api.tests.helpers import TestResponse
from api.tests.social_test_case import SocialTestCase


class IgnoringTests(SocialTestCase):
    """Ignorieren beendet die Freundschaft, sperrt Anfragen und gilt je Richtung fuer sich."""

    def test_ignorieren_loest_die_freundschaft_fuer_beide(self) -> None:
        self.befriend(self.as_anna, self.bert)
        self.befriend(self.as_bert, self.anna)

        response: TestResponse = self.ignore(self.as_anna, self.bert)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(self.names(self.as_anna)["ignored"], ["bert"])
        self.assertEqual(self.names(self.as_anna)["friends"], [])
        # Bert steht in keiner Liste, die er sieht.
        self.assertEqual(self.names(self.as_bert), {"friends": [], "incoming": [], "outgoing": [], "ignored": []})

    def test_anfragen_werden_in_beiden_richtungen_abgewiesen(self) -> None:
        self.befriend(self.as_bert, self.anna)
        self.ignore(self.as_anna, self.bert)

        from_ignored: TestResponse = self.befriend(self.as_bert, self.anna)
        to_ignored: TestResponse = self.befriend(self.as_anna, self.bert)

        self.assertEqual(from_ignored.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(from_ignored.data, {"detail": "Dieser Spieler ignoriert dich."})
        self.assertEqual(to_ignored.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(to_ignored.data, {"detail": "Du ignorierst diesen Spieler."})
        self.assertFalse(FriendRequest.objects.exists())

    def test_jeder_hebt_nur_sein_eigenes_ignorieren_auf(self) -> None:
        self.ignore(self.as_anna, self.bert)
        self.ignore(self.as_bert, self.anna)
        # Auch das Loesen einer Freundschaft hebt es nicht auf.
        self.as_bert.delete(f"/api/client/friends/{self.anna.identifier}/")

        self.as_bert.delete(f"/api/client/ignored/{self.anna.identifier}/")

        self.assertEqual(self.names(self.as_anna)["ignored"], ["bert"])
        self.assertEqual(self.befriend(self.as_bert, self.anna).status_code, status.HTTP_403_FORBIDDEN)

        self.as_anna.delete(f"/api/client/ignored/{self.bert.identifier}/")

        self.assertEqual(self.befriend(self.as_bert, self.anna).data, {"status": "requested"})

    def test_sich_selbst_ignorieren_geht_nicht(self) -> None:
        self.assertEqual(self.ignore(self.as_anna, self.anna).status_code, status.HTTP_400_BAD_REQUEST)
