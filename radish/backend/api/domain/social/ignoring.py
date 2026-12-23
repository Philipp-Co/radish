from django.db import transaction

from api.domain.errors import Conflict, Forbidden
from api.domain.social.bonds import cut_friendship
from api.domain.social.users import between, check_not_self, lock_pair
from api.models.social import GameInvitation, Relationship


def is_ignored(by: int, user_id: int) -> bool:
    """Prueft, ob ein User einen anderen ignoriert.

    Args:
        by: Id dessen, der vielleicht ignoriert.
        user_id: Id des vielleicht Ignorierten.

    Returns:
        True, wenn "by" den User ignoriert; die Gegenrichtung zaehlt nicht.
    """
    return Relationship.objects.filter(user_id=by, other_id=user_id, ignores=True).exists()


def check_reachable(user_id: int, other_id: int) -> None:
    """Prueft, dass ein User einen anderen anschreiben, anfragen oder einladen darf.

    Args:
        user_id: Id des handelnden Users.
        other_id: Id des Ziels.

    Raises:
        Invalid: Das Ziel ist man selbst.
        Conflict: Der Handelnde ignoriert das Ziel; das gilt auch, wenn sich
            beide ignorieren.
        Forbidden: Das Ziel ignoriert den Handelnden.
    """
    check_not_self(user_id, other_id)
    if is_ignored(by=user_id, user_id=other_id):
        raise Conflict("Du ignorierst diesen Spieler.")
    if is_ignored(by=other_id, user_id=user_id):
        raise Forbidden("Dieser Spieler ignoriert dich.")


def ignore(user_id: int, other_id: int) -> None:
    """Laesst einen User einen anderen ignorieren; Freundschaft, Anfragen und Einladungen enden.

    Args:
        user_id: Id dessen, der ignoriert.
        other_id: Id des Ignorierten.

    Raises:
        Invalid: Das Ziel ist man selbst.
    """
    check_not_self(user_id, other_id)
    with transaction.atomic():
        lock_pair(user_id, other_id)
        cut_friendship(user_id, other_id)
        GameInvitation.objects.filter(between(user_id, other_id)).delete()
        Relationship.objects.get_or_create(user_id=user_id, other_id=other_id, defaults={"ignores": True})


def stop_ignoring(user_id: int, other_id: int) -> None:
    """Hebt das eigene Ignorieren auf; eine fruehere Freundschaft lebt nicht wieder auf.

    Args:
        user_id: Id dessen, der ignoriert hat.
        other_id: Id des Ignorierten.
    """
    Relationship.objects.filter(user_id=user_id, other_id=other_id, ignores=True).delete()
