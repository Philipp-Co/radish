from django.db import models

IMPRESSUM_VALUE_MAX_LENGTH: int = 128


class Impressum(models.Model):
    """Die austauschbaren Werte des Impressums; es gibt hoechstens eine Zeile (domain/details.py)."""

    name = models.CharField(max_length=IMPRESSUM_VALUE_MAX_LENGTH, blank=True, default="")
    street = models.CharField(max_length=IMPRESSUM_VALUE_MAX_LENGTH, blank=True, default="")
    city = models.CharField(max_length=IMPRESSUM_VALUE_MAX_LENGTH, blank=True, default="")
    represented_by = models.CharField(max_length=IMPRESSUM_VALUE_MAX_LENGTH, blank=True, default="")
    phone = models.CharField(max_length=IMPRESSUM_VALUE_MAX_LENGTH, blank=True, default="")
    email = models.EmailField(blank=True, default="")
    register_court = models.CharField(max_length=IMPRESSUM_VALUE_MAX_LENGTH, blank=True, default="")
    register_number = models.CharField(max_length=IMPRESSUM_VALUE_MAX_LENGTH, blank=True, default="")
    vat_id = models.CharField(max_length=IMPRESSUM_VALUE_MAX_LENGTH, blank=True, default="")
    responsible_name = models.CharField(max_length=IMPRESSUM_VALUE_MAX_LENGTH, blank=True, default="")
    responsible_street = models.CharField(max_length=IMPRESSUM_VALUE_MAX_LENGTH, blank=True, default="")
    responsible_city = models.CharField(max_length=IMPRESSUM_VALUE_MAX_LENGTH, blank=True, default="")

    class Meta:
        db_table = "impressum"

    def __str__(self) -> str:
        return self.name
