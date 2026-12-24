from rest_framework import status
from rest_framework.test import APIClient

from api.models import Player
from api.models.social import ChatMessage
from api.tests.helpers import TestResponse
from api.tests.social_test_case import SocialTestCase

CHATS: str = "/api/client/chats/"


class ChatTests(SocialTestCase):
    """Nachrichten zwischen zwei Spielern: Format, Grenzen, Blaettern und wer sie sieht."""

    def send(self, client: APIClient, other: Player, text: object = "Hallo") -> TestResponse:
        """Sendet eine Nachricht an den anderen."""
        return client.post(f"{CHATS}{other.identifier}/", {"text": text}, format="json")

    def texts(self, client: APIClient, other: Player, query: str = "") -> list[str]:
        """Die Texte aus GET chats/<id>/ in der gelieferten Reihenfolge."""
        response: TestResponse = client.get(f"{CHATS}{other.identifier}/{query}")
        return [message["text"] for message in response.data["messages"]]

    def test_beide_sehen_dieselben_nachrichten_mit_absender(self) -> None:
        sent: TestResponse = self.send(self.as_anna, self.bert, "Lust auf eine Runde?")
        self.send(self.as_bert, self.anna, "Ja!")

        self.assertEqual(sent.status_code, status.HTTP_201_CREATED)
        self.assertEqual(set(sent.data), {"id", "sender", "text", "sent_at"})
        self.assertEqual(sent.data["sender"], self.anna.identifier)
        as_bert: TestResponse = self.as_bert.get(f"{CHATS}{self.anna.identifier}/")
        self.assertEqual(as_bert.data["messages"][1], sent.data)
        self.assertEqual(self.texts(self.as_anna, self.bert), ["Ja!", "Lust auf eine Runde?"])

    def test_fremde_gespraeche_bleiben_verborgen(self) -> None:
        self.send(self.as_anna, self.bert)
        carl: APIClient = self.client_for(self.create_player("carl"))

        self.assertEqual(self.texts(carl, self.anna), [])
        self.assertEqual(self.texts(carl, self.bert), [])
        self.assertEqual(carl.get(CHATS).data, {"chats": []})

    def test_hoechstens_20_nachrichten_je_abruf(self) -> None:
        number: int
        for number in range(21):
            self.send(self.as_anna, self.bert, str(number))

        first: TestResponse = self.as_bert.get(f"{CHATS}{self.anna.identifier}/")

        self.assertEqual([entry["text"] for entry in first.data["messages"]], [str(n) for n in range(20, 0, -1)])
        oldest: int = first.data["messages"][-1]["id"]
        self.assertEqual(self.texts(self.as_bert, self.anna, f"?before={oldest}"), ["0"])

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

    def test_gespraeche_mit_letzter_nachricht_neueste_zuerst(self) -> None:
        carl: Player = self.create_player("carl")
        self.send(self.as_anna, self.bert, "an bert")
        self.send(self.client_for(carl), self.anna, "von carl")
        self.send(self.as_bert, self.anna, "von bert")

        response: TestResponse
        # Player des Tokens, letzte Ids, Nachrichten, Namen.
        with self.assertNumQueries(4):
            response = self.as_anna.get(CHATS)

        chats: list[tuple[str, str]] = [
            (chat["player"]["name"], chat["last_message"]["text"]) for chat in response.data["chats"]
        ]
        self.assertEqual(chats, [("bert", "von bert"), ("carl", "von carl")])
        last_id: int = response.data["chats"][0]["last_message"]["id"]
        older: TestResponse = self.as_anna.get(CHATS, {"before": last_id})
        self.assertEqual([chat["player"]["name"] for chat in older.data["chats"]], ["carl"])

    def test_hoechstens_20_gespraeche_je_abruf(self) -> None:
        number: int
        for number in range(21):
            self.send(self.as_anna, self.create_player(f"spieler-{number}"))

        self.assertEqual(len(self.as_anna.get(CHATS).data["chats"]), 20)

    def test_ungueltiges_before_ist_ein_feldfehler(self) -> None:
        url: str
        for url in (CHATS, f"{CHATS}{self.bert.identifier}/"):
            before: str
            for before in ("abc", "0", "9" * 30):
                with self.subTest(url=url, before=before):
                    response: TestResponse = self.as_anna.get(url, {"before": before})
                    self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                    self.assertEqual(list(response.data), ["before"])

    def test_ignorieren_weist_neue_nachrichten_ab_und_laesst_alte_stehen(self) -> None:
        self.send(self.as_bert, self.anna, "alt")
        self.ignore(self.as_anna, self.bert)

        from_ignored: TestResponse = self.send(self.as_bert, self.anna, "neu")
        to_ignored: TestResponse = self.send(self.as_anna, self.bert, "neu")

        self.assertEqual(from_ignored.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(to_ignored.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(self.texts(self.as_anna, self.bert), ["alt"])

    def test_ungueltige_ziele(self) -> None:
        self.assertEqual(self.send(self.as_anna, self.anna).status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(
            self.as_anna.get(f"{CHATS}{self.anna.identifier}/").status_code, status.HTTP_400_BAD_REQUEST
        )
        self.assertEqual(self.as_anna.get(f"{CHATS}gibtsnet/").status_code, status.HTTP_404_NOT_FOUND)
