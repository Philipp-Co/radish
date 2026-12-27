from rest_framework import status
from rest_framework.test import APIClient

from api.models.forum import Rule
from api.tests.helpers import ADMIN_TOKEN, TestResponse
from api.tests.interfaces.forum.forum_test_case import ForumTestCase, forum_client

RULES_URL: str = "/api/forum/rules/"
ADMIN_RULES_URL: str = "/api/forum/admin/rules/"
RULE: dict[str, object] = {"number": 1, "name": "Freundlich bleiben", "description": "Auch nach einer Niederlage."}


class RuleApiTests(ForumTestCase):
    """Regeln liest jeder Benutzer des Forums; pflegen darf sie nur, wer "Admin-Forum" hat."""

    def setUp(self) -> None:
        super().setUp()
        self.rule_id: int = self.forum_admin.post(ADMIN_RULES_URL, RULE, format="json").json()["id"]
        self.rule_url: str = f"{ADMIN_RULES_URL}{self.rule_id}/"

    def _write_codes(self, client: APIClient) -> set[int]:
        return {
            client.post(ADMIN_RULES_URL, {**RULE, "number": 2, "name": "Neu"}, format="json").status_code,
            client.put(self.rule_url, {**RULE, "name": "Neu"}, format="json").status_code,
            client.delete(self.rule_url).status_code,
        }

    def test_regeln_lesen(self) -> None:
        expected: dict[str, object] = {"rules": [{"id": self.rule_id, **RULE}]}

        self.assertEqual(self.anna.get(RULES_URL).json(), expected)
        self.assertEqual(self.forum_admin.get(RULES_URL).json(), expected)
        self.assertEqual(self.forum_admin.post(RULES_URL).status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_admin_pflegt_regeln(self) -> None:
        second: dict[str, object] = {"number": 2, "name": "Kein Spam", "description": "Einmal genuegt."}

        created: TestResponse = self.forum_admin.post(ADMIN_RULES_URL, second, format="json")
        changed: TestResponse = self.forum_admin.put(self.rule_url, {**RULE, "number": 3}, format="json")

        self.assertEqual(created.status_code, status.HTTP_201_CREATED)
        self.assertEqual(created.json(), {"id": created.json()["id"], **second})
        self.assertEqual(changed.status_code, status.HTTP_200_OK)
        self.assertEqual(changed.json(), {"id": self.rule_id, **RULE, "number": 3})
        self.assertEqual(self.anna.get(RULES_URL).json(), {"rules": [created.json(), changed.json()]})
        self.assertEqual(self.forum_admin.delete(self.rule_url).status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(self.forum_admin.delete(self.rule_url).status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(self.anna.get(RULES_URL).json(), {"rules": [created.json()]})

    def test_fehlerhafte_eingaben(self) -> None:
        blank: dict[str, object] = {"number": "eins", "name": " ", "description": "x" * 1025}
        cases: list[tuple[dict[str, object], int, set[str]]] = [
            ({}, status.HTTP_400_BAD_REQUEST, {"number", "name", "description"}),
            (blank, status.HTTP_400_BAD_REQUEST, {"number", "name", "description"}),
            ({**RULE, "number": 0}, status.HTTP_400_BAD_REQUEST, {"number"}),
            ({**RULE, "number": 1000}, status.HTTP_400_BAD_REQUEST, {"number"}),
            ({**RULE, "name": "Neu"}, status.HTTP_409_CONFLICT, {"number"}),
            ({**RULE, "number": 999}, status.HTTP_409_CONFLICT, {"name"}),
        ]
        body: dict[str, object]
        expected: int
        fields: set[str]
        for body, expected, fields in cases:
            with self.subTest(body=body):
                response: TestResponse = self.forum_admin.post(ADMIN_RULES_URL, body, format="json")
                self.assertEqual((response.status_code, set(response.json())), (expected, fields))

        self.assertEqual(Rule.objects.count(), 1)

    def test_ohne_admin_forum_kein_zugang(self) -> None:
        radish_admin: APIClient = forum_client("radish-admin", ADMIN_TOKEN)

        self.assertEqual(self._write_codes(self.anna), {status.HTTP_403_FORBIDDEN})
        self.assertEqual(self._write_codes(radish_admin), {status.HTTP_403_FORBIDDEN})
        self.assertEqual(self._write_codes(APIClient()), {status.HTTP_401_UNAUTHORIZED})
        self.assertEqual(Rule.objects.get().name, RULE["name"])
