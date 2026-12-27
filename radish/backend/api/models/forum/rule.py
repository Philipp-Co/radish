from typing import ClassVar

from api.models.forum.numbered_entry import NumberedEntry


class Rule(NumberedEntry):
    """Eine Regel des Forums."""

    label: ClassVar[str] = "Regel"

    class Meta:
        db_table = "forum_rule"
