# Bewusst aehnlich wie die Tests der anderen Module: sie sind unabhaengig
# voneinander und werden getrennt geprueft.
# pylint: disable=duplicate-code

from django.test import TestCase

from api.datenschutz.domain import details
from api.datenschutz.models import Datenschutz


class DatenschutzDetailsTests(TestCase):
    """Die Werte sind anfangs leer und lassen sich einzeln aendern."""

    def test_vor_dem_ersten_speichern_ist_jeder_wert_leer(self) -> None:
        document: details.DatenschutzDocument = details.current_document()

        self.assertEqual(set(document), {field.name for field in Datenschutz._meta.get_fields()} - {"id"})
        self.assertEqual(set(document.values()), {""})

    def test_aendern_laesst_andere_werte_stehen_und_es_bleibt_eine_zeile(self) -> None:
        details.update({"officer_name": "Erika Beispiel", "officer_email": "a@example.com"})

        changed: details.DatenschutzDocument = details.update({"officer_email": ""})

        self.assertEqual((changed["officer_name"], changed["officer_email"]), ("Erika Beispiel", ""))
        self.assertEqual(details.current_document(), changed)
        self.assertEqual(Datenschutz.objects.count(), 1)
