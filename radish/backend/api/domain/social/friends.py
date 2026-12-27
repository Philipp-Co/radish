from dataclasses import dataclass, field
from enum import StrEnum

from django.db import transaction
from django.db.models import Q

from api.domain.errors import Conflict
from api.domain.social.bonds import cut_friendship
from api.domain.social.reachability import check_reachable
from api.domain.social.users import lock_pair
from api.models.social import FriendRequest, Relationship

# So viele Freunde kann ein User hoechstens haben.
MAX_FRIENDS: int = 100


class FriendshipStatus(StrEnum):
    """Was aus dem Wunsch nach einer Freundschaft geworden ist."""

    REQUESTED = "requested"
    FRIENDS = "friends"


@dataclass
class BefriendResult:
    """Ergebnis von befriend; "changed" ist False, wenn Anfrage oder Freundschaft schon bestand."""

    status: FriendshipStatus
    changed: bool


@dataclass
class FriendLists:
    """Die Ids der anderen, nach ihrer Beziehung zu einem User: Freunde, Anfragen an ihn und von ihm, Ignorierte."""

    friends: list[int] = field(default_factory=list)
    incoming: list[int] = field(default_factory=list)
    outgoing: list[int] = field(default_factory=list)
    ignored: list[int] = field(default_factory=list)

    def user_ids(self) -> list[int]:
        """Liefert alle Ids aus den vier Listen."""
        return [*self.friends, *self.incoming, *self.outgoing, *self.ignored]


def befriend(user_id: int, other_id: int) -> BefriendResult:
    """Fragt eine Freundschaft an oder bestaetigt die Anfrage des anderen.

    Laesst sich wiederholen, ohne dass sich etwas aendert.

    Args:
        user_id: Id des handelnden Users.
        other_id: Id des gewuenschten Freundes.

    Returns:
        FRIENDS, wenn die Gegenanfrage vorlag oder beide schon Freunde sind,
        sonst REQUESTED; dazu, ob dieser Aufruf etwas geaendert hat.

    Raises:
        Invalid: Das Ziel ist man selbst.
        Conflict: Der Handelnde ignoriert das Ziel, oder einer der beiden hat
            schon MAX_FRIENDS Freunde.
        Forbidden: Das Ziel ignoriert den Handelnden.
    """
    with transaction.atomic():
        lock_pair(user_id, other_id)
        check_reachable(user_id, other_id)
        if Relationship.objects.filter(user_id=user_id, other_id=other_id).exists():
            return BefriendResult(FriendshipStatus.FRIENDS, changed=False)
        _check_room_for_friend(user_id, other_id)
        if FriendRequest.objects.filter(sender_id=other_id, recipient_id=user_id).exists():
            _confirm(user_id, other_id)
            return BefriendResult(FriendshipStatus.FRIENDS, changed=True)
        created: bool
        _, created = FriendRequest.objects.get_or_create(sender_id=user_id, recipient_id=other_id)
        return BefriendResult(FriendshipStatus.REQUESTED, changed=created)


def end_friendship(user_id: int, other_id: int) -> None:
    """Loest eine Freundschaft, lehnt eine Anfrage ab oder zieht die eigene zurueck.

    Gibt es nichts davon, geschieht nichts.

    Args:
        user_id: Id des handelnden Users.
        other_id: Id des anderen.
    """
    with transaction.atomic():
        lock_pair(user_id, other_id)
        cut_friendship(user_id, other_id)


def friend_lists(user_id: int) -> FriendLists:
    """Laedt alle Beziehungen und offenen Anfragen eines Users, in zwei Abfragen.

    Args:
        user_id: Id des Users.

    Returns:
        Die Ids der anderen, ohne bestimmte Reihenfolge.
    """
    lists: FriendLists = FriendLists()
    relationship: Relationship
    for relationship in Relationship.objects.filter(user_id=user_id):
        (lists.ignored if relationship.ignores else lists.friends).append(relationship.other_id)
    request: FriendRequest
    for request in FriendRequest.objects.filter(Q(sender_id=user_id) | Q(recipient_id=user_id)):
        if request.sender_id == user_id:
            lists.outgoing.append(request.recipient_id)
        else:
            lists.incoming.append(request.sender_id)
    return lists


def _check_room_for_friend(user_id: int, other_id: int) -> None:
    # Verlaesslich, weil jede neue Freundschaft beide User sperrt (lock_pair).
    if _has_max_friends(user_id):
        raise Conflict(f"Du hast schon {MAX_FRIENDS} Freunde, mehr sind nicht möglich.")
    if _has_max_friends(other_id):
        raise Conflict(f"Dieser Spieler hat schon {MAX_FRIENDS} Freunde, mehr sind nicht möglich.")


def _has_max_friends(user_id: int) -> bool:
    return Relationship.objects.filter(user_id=user_id, ignores=False).count() >= MAX_FRIENDS


def _confirm(user_id: int, other_id: int) -> None:
    cut_friendship(user_id, other_id)
    Relationship.objects.bulk_create(
        [Relationship(user_id=user_id, other_id=other_id), Relationship(user_id=other_id, other_id=user_id)]
    )
