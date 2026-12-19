from unittest import mock

from asgiref.typing import ASGIReceiveCallable, ASGISendCallable
from django.contrib.auth.base_user import AbstractBaseUser
from django.contrib.auth.models import AnonymousUser
from django.test import TransactionTestCase
from rest_framework_simplejwt.exceptions import InvalidToken

from api.interfaces.auth.middleware import KeycloakTokenAuthMiddleware, UserWebSocketScope
from api.tests.helpers import PLAYER_TOKEN, User

# Die Pruefung gegen Keycloak (JWKS) ersetzen die Tests; was danach mit dem
# Ergebnis geschieht, ist der Gegenstand.
VALIDATE: str = "api.interfaces.auth.authentication.KeycloakJWTAuthentication.get_validated_token"
GET_USER: str = "api.interfaces.auth.authentication.KeycloakJWTAuthentication.get_user"


class KeycloakTokenAuthMiddlewareTests(TransactionTestCase):
    """
    Die Middleware legt User und validiertes Token des Query-Strings in den
    Scope (scope["user"], scope["auth"]); was daraus folgt, entscheidet der
    Consumer (test_consumer.py). TransactionTestCase wegen
    database_sync_to_async.
    """

    async def _scope_after(self, query_string: bytes) -> UserWebSocketScope:
        seen: list[UserWebSocketScope] = []

        async def app(scope: UserWebSocketScope, _receive: ASGIReceiveCallable, _send: ASGISendCallable) -> None:
            seen.append(scope)

        # receive/send ruft die Middleware nicht auf, sie reicht sie nur durch.
        receive: mock.AsyncMock = mock.AsyncMock()
        send: mock.AsyncMock = mock.AsyncMock()
        # Der Scope ist fuer diesen Test nur so weit gefuellt, wie die
        # Middleware ihn liest.
        scope: UserWebSocketScope = {"type": "websocket", "query_string": query_string}  # type: ignore[typeddict-item]
        await KeycloakTokenAuthMiddleware(app)(scope, receive, send)  # type: ignore[arg-type]
        return seen[0]

    async def test_gueltiges_token_landet_mit_user_im_scope(self) -> None:
        user: AbstractBaseUser = await User.objects.acreate(username="spieler")
        scope: UserWebSocketScope
        with mock.patch(VALIDATE, return_value=PLAYER_TOKEN), mock.patch(GET_USER, return_value=user):
            scope = await self._scope_after(b"token=abc")

        self.assertEqual(scope["user"], user)
        self.assertEqual(scope["auth"], PLAYER_TOKEN)

    async def test_ungueltiges_token_ergibt_anonym_ohne_token(self) -> None:
        scope: UserWebSocketScope
        with mock.patch(VALIDATE, side_effect=InvalidToken("abgelaufen")):
            scope = await self._scope_after(b"token=abc")

        self.assertIsInstance(scope["user"], AnonymousUser)
        self.assertIsNone(scope["auth"])

    async def test_ohne_token_anonym_ohne_token(self) -> None:
        scope: UserWebSocketScope = await self._scope_after(b"")

        self.assertIsInstance(scope["user"], AnonymousUser)
        self.assertIsNone(scope["auth"])
