from rest_framework import status
from rest_framework.test import APIClient

from api.models.forum import RulesIntro
from api.tests.helpers import ADMIN_TOKEN, TestResponse
from api.tests.interfaces.forum.forum_test_case import ForumTestCase, forum_client

INTRO_URL: str = "/api/forum/rules/intro/"
ADMIN_INTRO_URL: str = "/api/forum/admin/rules/intro/"


class RulesIntroApiTests(ForumTestCase):
    """Den Text der Regelseite liest jeder Benutzer des Forums; aendern darf ihn nur "Admin-Forum"."""

    def _put(self, client: APIClient, content: str) -> TestResponse:
        response: TestResponse = client.put(ADMIN_INTRO_URL, {"content": content}, format="json")
        return response

    def test_admin_fuellt_ersetzt_und_leert_den_text(self) -> None:
        self.assertEqual(self.anna.get(INTRO_URL).json(), {"content": ""})

        content: str
        for content in ("Willkommen.\nBitte lesen.", "ü" * 4096, ""):
            with self.subTest(length=len(content)):
                response: TestResponse = self._put(self.forum_admin, content)

                self.assertEqual((response.status_code, response.json()), (status.HTTP_200_OK, {"content": content}))
                self.assertEqual(self.anna.get(INTRO_URL).json(), {"content": content})
        self.assertEqual(RulesIntro.objects.count(), 1)

    def test_zu_langer_oder_fehlender_text_ist_ein_feldfehler(self) -> None:
        too_long: TestResponse = self._put(self.forum_admin, "x" * 4097)
        missing: TestResponse = self.forum_admin.put(ADMIN_INTRO_URL, {}, format="json")

        response: TestResponse
        for response in (too_long, missing):
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
            self.assertEqual(set(response.json()), {"content"})
        self.assertFalse(RulesIntro.objects.exists())

    def test_ohne_admin_forum_bleibt_der_text_wie_er_ist(self) -> None:
        radish_admin: APIClient = forum_client("radish-admin", ADMIN_TOKEN)

        self.assertEqual(self._put(self.anna, "Neu").status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self._put(radish_admin, "Neu").status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self._put(APIClient(), "Neu").status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(APIClient().get(INTRO_URL).status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertFalse(RulesIntro.objects.exists())
