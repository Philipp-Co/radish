from django.db import transaction

from api.domain.social import chat
from api.domain.social.bonds import cut_friendship
from api.domain.social.users import between, check_not_self, lock_pair
from api.models.social import GameInvitation, Relationship


def ignore(user_id: int, other_id: int) -> None:
    """Laesst einen User einen anderen ignorieren; Freundschaft, Anfragen und Einladungen enden.

    Was vom Ignorierten noch auf den User wartet, wird geloescht; neue Nachrichten
    weist chat.send ab. Was der User ihm geschrieben hat, bleibt.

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
        chat.discard_from(user_id, other_id)
        Relationship.objects.get_or_create(user_id=user_id, other_id=other_id, defaults={"ignores": True})


def stop_ignoring(user_id: int, other_id: int) -> None:
    """Hebt das eigene Ignorieren auf; eine fruehere Freundschaft lebt nicht wieder auf.

    Args:
        user_id: Id dessen, der ignoriert hat.
        other_id: Id des Ignorierten.
    """
    Relationship.objects.filter(user_id=user_id, other_id=other_id, ignores=True).delete()
