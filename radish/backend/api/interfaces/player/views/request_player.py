"""
Der anfragende Nutzer und sein Player, aus dem validierten Access-Token
(KeycloakJWTAuthentication, api/interfaces/auth/authentication.py). Ein Client
hat keinen Einfluss darauf, welcher Player gemeint ist -- es gibt keinen
player_identifier im Request-Body.
"""

from typing import cast

# Djangos Standard-User-Model (kein AUTH_USER_MODEL).
# pylint: disable-next=imported-auth-user
from django.contrib.auth.models import AnonymousUser, User
from rest_framework.request import Request
from rest_framework_simplejwt.tokens import Token

from api.domain.players import player_for_user
from api.models import Player


def request_user(request: Request) -> User:
    """Der angemeldete User; IsAuthenticated laesst keinen AnonymousUser durch."""
    user: User | AnonymousUser = request.user
    assert not isinstance(user, AnonymousUser)
    return user


def token_name(request: Request) -> str:
    """Der Keycloak-Benutzername ("preferred_username") aus dem Token, sonst ""."""
    # DRF typisiert request.auth mit seinem eigenen authtoken-Token; hier setzt
    # es aber KeycloakJWTAuthentication, also ein simplejwt-Token (verhaelt
    # sich wie ein Mapping auf seine Klaims).
    token: Token | None = cast(Token | None, request.auth)
    return (token.get("preferred_username") if token is not None else None) or ""


def request_player(request: Request) -> Player:
    """Der Player des anfragenden Users; legt ihn an, wenn es noch keinen gibt."""
    return player_for_user(request_user(request), token_name(request))
