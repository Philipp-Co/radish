from django.db.models import Q

from api.domain.social.users import between
from api.models.social import FriendRequest, Relationship


def cut_friendship(user_id: int, other_id: int) -> None:
    """Loescht Freundschaft und Anfragen zwischen zwei Usern, in beiden Richtungen.

    Wer den anderen ignoriert, ignoriert ihn weiter. Erwartet eine Transaktion,
    die beide User gesperrt haelt (users.lock_pair).

    Args:
        user_id: Id des einen Users.
        other_id: Id des anderen Users.
    """
    FriendRequest.objects.filter(between(user_id, other_id)).delete()
    Relationship.objects.filter(
        Q(user_id=user_id, other_id=other_id) | Q(user_id=other_id, other_id=user_id), ignores=False
    ).delete()
