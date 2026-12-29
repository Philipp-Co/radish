from api.tests.architecture.helpers import API_DIR, ArchitectureTestCase, imported_names

# Der Cache selbst und die Decorators, die ganze Antworten speichern (cache_page).
CACHE_MODULES: tuple[str, ...] = ("django.core.cache", "django.views.decorators.cache")


class CachingArchitectureTests(ArchitectureTestCase):
    """Wer Djangos Cache benutzen darf; das gilt fuer jedes Subsystem."""

    def test_nur_caching_benutzt_djangos_cache(self) -> None:
        """
        Zwischengespeichert wird nur ueber api.domain.caching (ADR 12). cache_page
        antwortete vor der Pruefung von Token und Rolle, und wer den Cache direkt
        benutzt, umgeht die Generationen, die einen alten Stand verdraengen.
        """
        users: set[str] = {
            str(file.relative_to(API_DIR))
            for file in API_DIR.rglob("*.py")
            if file.relative_to(API_DIR).parts[0] != "tests"
            and any(name.startswith(CACHE_MODULES) for name in imported_names(file))
        }
        self.assertEqual(users, {"domain/caching.py"})
