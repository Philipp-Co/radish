from typing import ClassVar, Self

from django.db import models

# Die Nummer vergibt ein Forum-Admin, von 1 bis zu dieser.
ENTRY_NUMBER_MAX: int = 999
# So viele Zeichen duerfen Name und Beschreibung hoechstens haben.
ENTRY_NAME_MAX_LENGTH: int = 128
ENTRY_DESCRIPTION_MAX_LENGTH: int = 1024


class NumberedEntry(models.Model):
    """
    Ein Eintrag einer nummerierten Liste auf der Regelseite des Forums; nach der
    Nummer wird sortiert, Luecken sind erlaubt. Ohne eigene Tabelle: jede Liste hat
    ihre, Nummer und Name sind deshalb nur innerhalb einer Liste eindeutig.
    """

    # Wie ein Eintrag in Meldungen heisst. Sie lauten "Eine ..." und "Diese ...",
    # das Wort muss also weiblich sein.
    label: ClassVar[str]
    # Nur fuer mypy: den Manager legt Django erst an den Unterklassen an.
    objects: ClassVar[models.Manager[Self]]

    number = models.PositiveSmallIntegerField(unique=True)
    name = models.CharField(max_length=ENTRY_NAME_MAX_LENGTH, unique=True)
    description = models.CharField(max_length=ENTRY_DESCRIPTION_MAX_LENGTH)

    class Meta:
        abstract = True

    def __str__(self) -> str:
        return self.name
