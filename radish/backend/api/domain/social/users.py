from django.db.models import Q

from api.domain.errors import Invalid
from api.models.social import User


def check_not_self(user_id: int, other_id: int) -> None:
    """Prueft, dass der andere nicht man selbst ist.

    Args:
        user_id: Id des handelnden Users.
        other_id: Id des Ziels.

    Raises:
        Invalid: Beide Ids sind gleich.
    """
    if user_id == other_id:
        raise Invalid("Das bist du selbst.")


def ensure_users(user_id: int, other_id: int) -> None:
    """Legt die beiden User an, soweit es sie noch nicht gibt.

    Args:
        user_id: Id des einen Users (Wert von Player.id).
        other_id: Id des anderen Users.
    """
    # Die kleinere Id zuerst: legen zwei Anfragen dasselbe Paar an, wartet die
    # eine auf die andere, statt dass sich beide verklemmen.
    User.objects.bulk_create([User(id=pk) for pk in sorted({user_id, other_id})], ignore_conflicts=True)


def lock_pair(user_id: int, other_id: int) -> None:
    """Sperrt zwei User bis zum Ende der laufenden Transaktion.

    Damit laeuft alles, was die Beziehung der beiden aendert, nacheinander.
    Fehlende User werden angelegt. Gesperrt wird die kleinere Id zuerst.

    Args:
        user_id: Id des einen Users.
        other_id: Id des anderen Users.
    """
    ensure_users(user_id, other_id)
    # no_key: das Einfuegen von Zeilen, die auf die User verweisen, wartet nicht.
    list(User.objects.select_for_update(no_key=True).filter(id__in=(user_id, other_id)).order_by("id"))


def between(user_id: int, other_id: int) -> Q:
    """Filtert Zeilen mit Absender und Empfaenger auf die zwischen zwei Usern, in beiden Richtungen.

    Args:
        user_id: Id des einen Users.
        other_id: Id des anderen Users.

    Returns:
        Der Filter ueber "sender" und "recipient".
    """
    return Q(sender_id=user_id, recipient_id=other_id) | Q(sender_id=other_id, recipient_id=user_id)
