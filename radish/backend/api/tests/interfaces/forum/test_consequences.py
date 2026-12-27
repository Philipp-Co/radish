from rest_framework import status
from rest_framework.test import APIClient

from api.models.forum import Consequence, Rule
from api.tests.helpers import TestResponse
from api.tests.interfaces.forum.forum_test_case import ForumTestCase

CONSEQUENCES_URL: str = "/api/forum/consequences/"
ADMIN_CONSEQUENCES_URL: str = "/api/forum/admin/consequences/"
WARNING: dict[str, object] = {"number": 1, "name": "Verwarnung", "description": "Beim ersten Mal."}


class ConsequenceApiTests(ForumTestCase):
    """Konsequenzen haben eigene Adressen; was dort geschieht, laesst die Regeln in Ruhe."""

    def test_admin_pflegt_konsequenzen_und_benutzer_lesen_sie(self) -> None:
        created: TestResponse = self.forum_admin.post(ADMIN_CONSEQUENCES_URL, WARNING, format="json")
        url: str = f"{ADMIN_CONSEQUENCES_URL}{created.json()['id']}/"
        taken: TestResponse = self.forum_admin.post(ADMIN_CONSEQUENCES_URL, WARNING, format="json")
        changed: TestResponse = self.forum_admin.put(url, {**WARNING, "number": 3}, format="json")

        self.assertEqual(created.status_code, status.HTTP_201_CREATED)
        self.assertEqual(taken.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(taken.json(), {"number": ["Eine Konsequenz mit dieser Nummer gibt es schon."]})
        self.assertEqual(changed.json(), {"id": created.json()["id"], **WARNING, "number": 3})
        self.assertEqual(self.anna.get(CONSEQUENCES_URL).json(), {"consequences": [changed.json()]})
        self.assertEqual(self.anna.get("/api/forum/rules/").json(), {"rules": []})
        self.assertEqual(self.forum_admin.delete(url).status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Consequence.objects.exists())

    def test_die_adresse_der_konsequenzen_erreicht_keine_regel(self) -> None:
        rule: Rule = Rule.objects.create(number=1, name="Regel", description="Bleibt.")
        url: str = f"{ADMIN_CONSEQUENCES_URL}{rule.id}/"

        response: TestResponse = self.forum_admin.delete(url)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(response.json(), {"detail": "Diese Konsequenz gibt es nicht."})
        self.assertEqual(self.forum_admin.put(url, WARNING, format="json").status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(Rule.objects.get().name, "Regel")

    def test_ohne_admin_forum_nur_lesen_und_ohne_anmeldung_gar_nichts(self) -> None:
        self.assertEqual(
            self.anna.post(ADMIN_CONSEQUENCES_URL, WARNING, format="json").status_code, status.HTTP_403_FORBIDDEN
        )
        self.assertEqual(APIClient().get(CONSEQUENCES_URL).status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertFalse(Consequence.objects.exists())
