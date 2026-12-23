from django.test import TestCase

from api.domain.errors import Conflict, NotFound
from api.domain.social import ignoring, invitations
from api.domain.social.lobby_gateway import LobbyGateway
from api.models.social import GameInvitation


class FakeLobbies(LobbyGateway):
    """Lobbys im Speicher: wer eine offene hat und wer darin sitzt."""

    def __init__(self) -> None:
        self.guests: dict[int, list[int]] = {}

    def open(self, host_id: int) -> None:
        """Eroeffnet eine Lobby; Conflict, wenn der Host schon eine hat."""
        if host_id in self.guests:
            raise Conflict("Schon in einem Spiel.")
        self.guests[host_id] = []

    def join(self, host_id: int, guest_id: int) -> None:
        """Setzt den Gast hinein; NotFound ohne Lobby."""
        if host_id not in self.guests:
            raise NotFound("Keine Lobby.")
        self.guests[host_id].append(guest_id)


class InvitationRuleTests(TestCase):
    """Die Regeln der Einladungen allein, ohne Player und ohne Spiel: social ist in sich abgeschlossen (ADR 3)."""

    def setUp(self) -> None:
        self.lobbies: FakeLobbies = FakeLobbies()

    def test_annehmen_verbraucht_die_einladung(self) -> None:
        invitations.invite(self.lobbies, 1, 2)
        self.assertEqual(invitations.inviting_users(2), [1])

        invitations.accept(self.lobbies, 1, 2)

        self.assertEqual(self.lobbies.guests, {1: [2]})
        with self.assertRaises(NotFound):
            invitations.accept(self.lobbies, 1, 2)
        self.assertEqual(self.lobbies.guests, {1: [2]})

    def test_ohne_lobby_entsteht_keine_einladung(self) -> None:
        self.lobbies.open(1)

        with self.assertRaises(Conflict):
            invitations.invite(self.lobbies, 1, 2)

        self.assertFalse(GameInvitation.objects.exists())

    def test_ignorieren_wird_vor_der_lobby_geprueft(self) -> None:
        ignoring.ignore(1, 2)

        with self.assertRaises(Conflict):
            invitations.invite(self.lobbies, 1, 2)

        self.assertEqual(self.lobbies.guests, {})
