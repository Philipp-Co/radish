from django.db import models

LICENSE_VALUE_MAX_LENGTH: int = 128
LICENSE_URL_MAX_LENGTH: int = 512


class License(models.Model):
    """Eine Schrift oder Bibliothek, die radish ausliefert, mit ihrer Lizenz."""

    name = models.CharField(max_length=LICENSE_VALUE_MAX_LENGTH)
    usage = models.CharField(max_length=LICENSE_VALUE_MAX_LENGTH)
    license = models.CharField(max_length=LICENSE_VALUE_MAX_LENGTH)
    # Kein URLField: Lizenztexte der Schriften liegen als Pfad auf dem eigenen Server.
    license_url = models.CharField(max_length=LICENSE_URL_MAX_LENGTH)

    class Meta:
        db_table = "lizenzen_license"

    def __str__(self) -> str:
        return self.name
