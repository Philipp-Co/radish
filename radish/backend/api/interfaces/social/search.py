from api.domain.players import player_by_name
from api.domain.social.search import SocialSearch


# Die Schnittstelle besteht bewusst nur aus der einen Suche.
# pylint: disable-next=too-few-public-methods
class PlayerSearch(SocialSearch):
    """Sucht unter den Playern des Backends; die Id des Users ist die des Players."""

    def find_by_name(self, name: str) -> int:
        """Siehe SocialSearch.find_by_name."""
        return player_by_name(name).id
