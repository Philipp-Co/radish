from django.db import models

OFFICER_NAME_MAX_LENGTH: int = 128


class Datenschutz(models.Model):
    """
    Die austauschbaren Werte der Datenschutzseite, bisher nur der Datenschutzbeauftragte; die Texte
    stehen im Frontend. Es gibt hoechstens eine Zeile (domain/details.py).
    """

    officer_name = models.CharField(max_length=OFFICER_NAME_MAX_LENGTH, blank=True, default="")
    officer_email = models.EmailField(blank=True, default="")

    class Meta:
        db_table = "datenschutz"

    def __str__(self) -> str:
        return self.officer_name
