from abc import ABC, abstractmethod

from api.domain.errors import NotFound


# Die Schnittstelle besteht bewusst nur aus der einen Suche.
# pylint: disable-next=too-few-public-methods
class SocialSearch(ABC):
    """
    Findet User ueber ihren Namen. social kennt selbst keine Namen, nur Ids;
    die Umsetzung reicht die Interface-Schicht herein (ADR 3).
    """

    @abstractmethod
    def find_by_name(self, name: str) -> int:
        """Sucht den User mit genau diesem Namen.

        Args:
            name: Der ganze Name; Gross- und Kleinschreibung ist egal.

        Returns:
            Die Id des Users.

        Raises:
            NotFound: Es gibt keinen User mit diesem Namen.
        """


def find_user(search: SocialSearch, user_id: int, name: str) -> int:
    """Sucht einen anderen User ueber seinen Namen.

    Args:
        search: Die Suche, die Namen kennt.
        user_id: Id des suchenden Users; er findet sich nicht selbst.
        name: Der ganze Name des Gesuchten.

    Returns:
        Die Id des gefundenen Users.

    Raises:
        NotFound: Es gibt keinen User mit diesem Namen, oder es ist der
            Suchende selbst.
    """
    found_id: int = search.find_by_name(name)
    if found_id == user_id:
        raise NotFound("Das bist du selbst.")
    return found_id
