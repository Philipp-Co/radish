from rest_framework import status
from rest_framework.test import APIClient

from api.domain.social import chat
from api.models import Player
from api.models.notifications import Notification
from api.models.social import ChatMessage
from api.tests.helpers import TestResponse
from api.tests.social_test_case import SocialTestCase

CHATS: str = "/api/client/chats/"


class ChatTests(SocialTestCase):
    """Nachrichten zwischen zwei Spielern: Format, Grenzen, Abholen und wer sie sieht."""

    def send(self, client: APIClient, other: Player, text: object = "Hallo") -> TestResponse:
        """Sendet eine Nachricht an den anderen."""
        return client.post(f"{CHATS}{other.identifier}/", {"text": text}, format="json")

    def texts(self, client: APIClient, other: Player) -> list[str]:
        """Die Texte aus GET chats/<id>/ in der gelieferten Reihenfolge."""
        response: TestResponse = client.get(f"{CHATS}{other.identifier}/")
        return [message["text"] for message in response.data["messages"]]

    def confirm(self, client: APIClient, other: Player, ids: object) -> TestResponse:
        """Bestaetigt den Empfang von Nachrichten des anderen."""
        return client.post(f"{CHATS}{other.identifier}/received/", {"ids": ids}, format="json")

    def test_nur_der_empfaenger_sieht_eine_nachricht(self) -> None:
        sent: TestResponse = self.send(self.as_anna, self.bert, "Lust auf eine Runde?")

        self.assertEqual(sent.status_code, status.HTTP_201_CREATED)
        self.assertEqual(set(sent.data), {"id", "sender", "text", "sent_at"})
        self.assertEqual(sent.data["sender"], self.anna.identifier)
        as_bert: TestResponse = self.as_bert.get(f"{CHATS}{self.anna.identifier}/")
        self.assertEqual(as_bert.data, {"messages": [sent.data]})
        self.assertEqual(self.texts(self.as_anna, self.bert), [])

    def test_lesen_loescht_nichts_erst_die_bestaetigung(self) -> None:
        ids: list[int] = [self.send(self.as_anna, self.bert, str(number)).data["id"] for number in range(3)]
        self.as_bert.get(CHATS)
        self.assertEqual(self.texts(self.as_bert, self.anna), ["0", "1", "2"])
        self.assertEqual(self.texts(self.as_bert, self.anna), ["0", "1", "2"])

        # Zweimal: die Bestaetigung laesst sich wiederholen.
        for _ in range(2):
            self.assertEqual(self.confirm(self.as_bert, self.anna, ids[:2]).status_code, status.HTTP_204_NO_CONTENT)
            self.assertEqual(list(ChatMessage.objects.values_list("id", flat=True)), ids[2:])

    def test_bestaetigen_loescht_nur_eigene_post_dieses_absenders(self) -> None:
        carl: Player = self.create_player("carl")
        ids: list[int] = [
            self.send(self.client_for(carl), self.bert).data["id"],
            self.send(self.as_bert, self.anna).data["id"],
            self.send(self.as_anna, carl).data["id"],
        ]

        self.assertEqual(self.confirm(self.as_bert, self.anna, ids).status_code, status.HTTP_204_NO_CONTENT)

        self.assertEqual(ChatMessage.objects.count(), 3)

    def test_ungueltige_bestaetigung_ist_ein_feldfehler(self) -> None:
        ids: object
        for ids in ([], list(range(1, 66)), ["abc"], [0], [10**30], None):
            with self.subTest(ids=ids):
                response: TestResponse = self.confirm(self.as_anna, self.bert, ids)
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertEqual(list(response.data), ["ids"])

    def test_fremde_gespraeche_bleiben_verborgen(self) -> None:
        self.send(self.as_anna, self.bert)
        carl: APIClient = self.client_for(self.create_player("carl"))

        self.assertEqual(self.texts(carl, self.anna), [])
        self.assertEqual(self.texts(carl, self.bert), [])
        self.assertEqual(carl.get(CHATS).data, {"chats": []})

    def test_text_hat_1_bis_128_zeichen(self) -> None:
        # Gezaehlt werden Zeichen, nicht Bytes.
        self.assertEqual(self.send(self.as_anna, self.bert, "ü" * 128).status_code, status.HTTP_201_CREATED)

        text: object
        for text in ("x" * 129, "", "   ", None):
            with self.subTest(text=text):
                response: TestResponse = self.send(self.as_anna, self.bert, text)
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertEqual(list(response.data), ["text"])
        self.assertEqual(ChatMessage.objects.count(), 1)

    def test_wartende_gespraeche_mit_neuester_nachricht_neueste_zuerst(self) -> None:
        carl: Player = self.create_player("carl")
        self.send(self.client_for(carl), self.anna, "von carl")
        self.send(self.as_bert, self.anna, "alt")
        self.send(self.as_bert, self.anna, "von bert")
        self.send(self.as_anna, carl, "an carl")

        response: TestResponse
        # Player des Tokens, Nachrichten, Namen.
        with self.assertNumQueries(3):
            response = self.as_anna.get(CHATS)

        chats: list[tuple[str, str]] = [
            (chat["player"]["name"], chat["last_message"]["text"]) for chat in response.data["chats"]
        ]
        self.assertEqual(chats, [("bert", "von bert"), ("carl", "von carl")])

    def test_ignorieren_weist_neue_nachrichten_ab_und_loescht_wartende(self) -> None:
        self.send(self.as_bert, self.anna, "alt")
        self.send(self.as_anna, self.bert, "bleibt")
        self.ignore(self.as_anna, self.bert)

        from_ignored: TestResponse = self.send(self.as_bert, self.anna, "neu")
        to_ignored: TestResponse = self.send(self.as_anna, self.bert, "neu")

        self.assertEqual(from_ignored.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(to_ignored.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(ChatMessage.objects.get().text, "bleibt")

    def test_hoechstens_64_nachrichten_warten_auf_einen_empfaenger(self) -> None:
        carl: Player = self.create_player("carl")
        number: int
        for number in range(32):
            chat.send(self.anna.id, self.bert.id, str(number))
            chat.send(carl.id, self.bert.id, str(number))

        rejected: TestResponse = self.send(self.as_anna, self.bert)

        self.assertEqual(rejected.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(
            rejected.data, {"detail": "Das Postfach dieses Spielers ist voll. Versuche es später noch einmal."}
        )
        self.assertEqual(ChatMessage.objects.count(), 64)
        self.assertFalse(Notification.objects.exists())
        self.assertEqual(self.send(self.as_anna, carl).status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.send(self.as_bert, self.anna).status_code, status.HTTP_201_CREATED)

        received: TestResponse = self.as_bert.get(f"{CHATS}{self.anna.identifier}/")
        self.confirm(self.as_bert, self.anna, [message["id"] for message in received.data["messages"]])
        self.assertEqual(self.send(self.as_anna, self.bert).status_code, status.HTTP_201_CREATED)

    def test_ungueltige_ziele(self) -> None:
        self.assertEqual(self.send(self.as_anna, self.anna).status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(
            self.as_anna.get(f"{CHATS}{self.anna.identifier}/").status_code, status.HTTP_400_BAD_REQUEST
        )
        self.assertEqual(self.as_anna.get(f"{CHATS}gibtsnet/").status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(
            self.as_anna.post(f"{CHATS}gibtsnet/received/", {"ids": [1]}, format="json").status_code,
            status.HTTP_404_NOT_FOUND,
        )
