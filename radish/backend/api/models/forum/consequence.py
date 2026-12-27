from typing import ClassVar

from api.models.forum.numbered_entry import NumberedEntry


class Consequence(NumberedEntry):
    """Eine Konsequenz, die im Forum droht; sie gehoert zu keiner bestimmten Regel."""

    label: ClassVar[str] = "Konsequenz"

    class Meta:
        db_table = "forum_consequence"
