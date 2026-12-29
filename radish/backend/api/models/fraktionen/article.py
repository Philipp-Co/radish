from django.db import models
from django.db.models import Q

# So lang wie die laengsten Namen im Armeekatalog (Species.name, Equipment.name).
ARTICLE_NAME_MAX_LENGTH: int = 255
# So viele Zeichen darf der Text einer Fraktion hoechstens haben ...
FACTION_TEXT_MAX_LENGTH: int = 8192
# ... und so viele der einer Einheit, einer Waffe oder eines Gegenstands.
ENTRY_TEXT_MAX_LENGTH: int = 2048

# So gross darf ein hochgeladenes Banner sein, in Byte. Viel mehr liesse Caddy nicht
# durch (deploy/Caddyfile, 25 MB fuer die ganze Anfrage).
BANNER_BYTES_MAX: int = 20 * 1024 * 1024
# So gross darf jedes andere hochgeladene Bild sein, in Byte.
ENTRY_IMAGE_BYTES_MAX: int = 5 * 1024 * 1024


class ArticleKind(models.TextChoices):
    """Wovon ein Artikel handelt."""

    FACTION = "faction", "Fraktion"
    UNIT = "unit", "Einheit"
    WEAPON = "weapon", "Waffe"
    EQUIPMENT = "equipment", "Ausrüstung"


class Article(models.Model):
    """
    Text und Bild zu einer Fraktion oder zu etwas aus ihrem Arsenal; das Bild einer
    Fraktion ist ihr Banner. Wozu er gehoert, sagen allein die Namen, die ein Admin
    eintraegt: Es gibt bewusst keinen Fremdschluessel auf den Armeekatalog. Passt ein
    Name dort zu nichts (mehr), bleibt der Artikel stehen und erscheint nur nicht.
    """

    kind = models.CharField(max_length=20, choices=ArticleKind.choices)
    faction = models.CharField(max_length=ARTICLE_NAME_MAX_LENGTH)
    # Leer bei der Fraktion selbst.
    name = models.CharField(max_length=ARTICLE_NAME_MAX_LENGTH, blank=True, default="")
    # Reiner Text. Die Grenze der uebrigen Arten prueft die domain.
    text = models.CharField(max_length=FACTION_TEXT_MAX_LENGTH, blank=True, default="")
    # Immer eine neu kodierte PNG (domain/images.py), nie die hochgeladenen Bytes.
    image = models.BinaryField(null=True)
    # Adresse des Bildes, neu mit jedem neuen Bild: Zu einer Id sind es immer dieselben Bytes.
    image_id = models.UUIDField(null=True, unique=True)

    class Meta:
        db_table = "fraktionen_article"
        constraints = [
            # Die Fraktion steht vorn, damit der Index auch alle Artikel einer Fraktion findet.
            models.UniqueConstraint(fields=["faction", "kind", "name"], name="unique_article"),
            models.CheckConstraint(
                condition=Q(kind=ArticleKind.FACTION, name="") | (~Q(kind=ArticleKind.FACTION) & ~Q(name="")),
                name="article_name_unless_faction",
            ),
            models.CheckConstraint(
                condition=Q(image__isnull=True, image_id__isnull=True)
                | Q(image__isnull=False, image_id__isnull=False),
                name="article_image_with_id",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.faction}/{self.name}" if self.name else self.faction
