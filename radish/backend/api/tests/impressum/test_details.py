# Bewusst aehnlich wie die Tests der anderen Module: sie sind unabhaengig
# voneinander und werden getrennt geprueft.
# pylint: disable=duplicate-code

from django.test import TestCase

from api.impressum.domain import details
from api.impressum.models import Impressum


class ImpressumDetailsTests(TestCase):
    """Die Werte sind anfangs leer und lassen sich einzeln aendern."""

    def test_vor_dem_ersten_speichern_ist_jeder_wert_leer(self) -> None:
        document: details.ImpressumDocument = details.current_document()

        self.assertEqual(set(document), {field.name for field in Impressum._meta.get_fields()} - {"id"})
        self.assertEqual(set(document.values()), {""})

    def test_aendern_laesst_andere_werte_stehen_und_es_bleibt_eine_zeile(self) -> None:
        details.update({"name": "Erika Beispiel", "email": "a@example.com"})

        changed: details.ImpressumDocument = details.update({"email": ""})

        self.assertEqual((changed["name"], changed["email"]), ("Erika Beispiel", ""))
        self.assertEqual(details.current_document(), changed)
        self.assertEqual(Impressum.objects.count(), 1)
