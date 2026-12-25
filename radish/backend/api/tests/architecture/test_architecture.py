"""
Architekturregeln des Backends als Tests (PyTestArch, wie ArchUnit fuer Java):
welche Pakete welche importieren duerfen.

Schichten: models (Datenbankmodelle) <- domain (Geschaeftslogik) <- interfaces
(HTTP und WebSocket). Nach unten importieren ist erlaubt, nach oben nicht. In
interfaces/ sind die Bereiche admin, player und servers voneinander
unabhaengig; auth (Login, Token, Rollen) duerfen alle nutzen, auth selbst
nutzt keinen Bereich. Was mehrere Bereiche brauchen, gehoert nach domain/.
"""

import ast
import re
from pathlib import Path

from django.test import SimpleTestCase
from pytestarch import EvaluableArchitecture, Rule, get_evaluable_architecture

# Das Paket api/ ist zugleich die Wurzel: so heissen die Module wie in den
# Importen ("api.domain..."), nicht nach dem Verzeichnis darueber.
API_DIR: Path = Path(__file__).resolve().parents[2]

AREAS: tuple[str, ...] = ("api.interfaces.admin", "api.interfaces.player", "api.interfaces.servers")


# Was die domain-Schicht nicht kennt: sie ist HTTP-frei, Fehler wirft sie als
# DomainError (domain/errors.py), die Antwort baut interfaces/exception_handler.py.
HTTP_MODULES: list[str] = ["rest_framework", "django.http"]

# Das Freundesystem (ADR 3): seine beiden Pakete, und was es aus api kennen darf.
SOCIAL: str = r"^api\.(domain|models)\.social(\.|$)"
SOCIAL_MAY_IMPORT: re.Pattern[str] = re.compile(SOCIAL + r"|^api\.domain\.errors$")

# "Radish sucht", ebenso abgeschlossen.
WANTED: str = r"^api\.(domain|models)\.wanted(\.|$)"
WANTED_MAY_IMPORT: re.Pattern[str] = re.compile(WANTED + r"|^api\.domain\.errors$")

# Die News, auf die Schichten verteilt (ADR 6). Ihre Interface-Schicht darf dazu
# die Rolle ihres Bereichs kennen.
NEWS: str = r"^api\.(domain|models|interfaces)\.news(\.|$)"
NEWS_MAY_IMPORT: re.Pattern[str] = re.compile(NEWS + r"|^api\.domain\.errors$")
NEWS_INTERFACES_MAY_IMPORT: re.Pattern[str] = re.compile(
    NEWS_MAY_IMPORT.pattern + r"|^api\.interfaces\.admin\.roles\.has_admin_role$"
)


# Impressum, Datenschutz und Lizenzen: drei Module derselben Bauart (ADR 6), die
# auch einander nicht kennen.
LEGAL_MODULES: tuple[str, ...] = ("impressum", "datenschutz", "lizenzen")

# Die Schichten, auf die sich jedes Modul verteilt (ADR 6), und was es daneben
# direkt unter api/ gibt.
LAYERS: tuple[str, ...] = ("models", "domain", "interfaces")
OTHER_PACKAGES: tuple[str, ...] = ("management", "migrations", "tests")

# Die Notifications: ihre drei Pakete, und was sie aus api kennen duerfen. Ihr
# WebSocket prueft die Rolle "Player".
NOTIFICATIONS: str = r"^api\.(domain|models|interfaces)\.notifications(\.|$)"
NOTIFICATIONS_MAY_IMPORT: re.Pattern[str] = re.compile(
    r"^api\.(domain|models)\.notifications(\.|$)|^api\.domain\.errors$"
)
NOTIFICATIONS_INTERFACES_MAY_IMPORT: re.Pattern[str] = re.compile(
    NOTIFICATIONS + r"|^api\.interfaces\.player\.roles\.has_player_role$"
)


def _imported_modules(node: ast.AST) -> list[str]:
    if isinstance(node, ast.ImportFrom):
        return ["." * node.level + (node.module or "")]
    if isinstance(node, ast.Import):
        return [alias.name for alias in node.names]
    return []


def _imports_from_api(file: Path) -> set[str]:
    tree: ast.Module = ast.parse(file.read_text(encoding="utf-8"))
    imported: set[str] = {name for node in ast.walk(tree) for name in _imported_modules(node)}
    # Relative Importe beginnen mit einem Punkt und zeigen ebenfalls nach api.
    return {name for name in imported if name.startswith((".", "api."))}


def _imported_names(file: Path) -> set[str]:
    """Wie _imports_from_api, aber samt Namen: "from api.models import news" ergibt "api.models.news"."""
    tree: ast.Module = ast.parse(file.read_text(encoding="utf-8"))
    names: set[str] = {
        f"{node.module}.{alias.name}"
        for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)
        for alias in node.names
    }
    return names | _imports_from_api(file)


def _files_of(module: str) -> list[Path]:
    """Alle Dateien eines Moduls, aus allen drei Schichten."""
    return [file for layer in LAYERS for file in (API_DIR / layer / module).rglob("*.py")]


def _is_interface(file: Path) -> bool:
    return file.relative_to(API_DIR).parts[0] == "interfaces"


def _is_outside_of(file: Path, module: str) -> bool:
    """Ob eine Datei weder zum Modul noch zu den Tests gehoert."""
    parts: tuple[str, ...] = file.relative_to(API_DIR).parts
    return parts[0] != "tests" and parts[1:2] != (module,)


def _legal_module_may_import(module: str, is_interface: bool) -> re.Pattern[str]:
    allowed: str = rf"^api\.(domain|models|interfaces)\.{module}(\.|$)|^api\.domain\.errors$"
    if is_interface:
        allowed += r"|^api\.interfaces\.admin\.roles\.has_admin_role$"
    return re.compile(allowed)


def _importers_of(module: str) -> set[str]:
    pattern: re.Pattern[str] = re.compile(rf"^api\.(domain|models|interfaces)\.{module}(\.|$)")
    return {
        str(file.relative_to(API_DIR))
        for file in API_DIR.rglob("*.py")
        if _is_outside_of(file, module) and any(pattern.search(name) for name in _imported_names(file))
    }


def _notification_importers() -> set[str]:
    return {
        str(file.relative_to(API_DIR))
        for file in API_DIR.rglob("*.py")
        if any(re.search(NOTIFICATIONS, name) for name in _imports_from_api(file))
    }


def _imports_of(file: Path) -> set[str]:
    tree: ast.Module = ast.parse(file.read_text(encoding="utf-8"))
    return {name for node in ast.walk(tree) for name in _imported_modules(node)}


def _http_imports(package_dir: Path) -> set[str]:
    imported: set[str] = set().union(*(_imports_of(file) for file in package_dir.rglob("*.py")))
    return {name for name in imported if any(f"{name}.".startswith(f"{module}.") for module in HTTP_MODULES)}


class ArchitectureTests(SimpleTestCase):
    evaluable: EvaluableArchitecture
    # Dieselbe Architektur samt fremder Bibliotheken, fuer Regeln ueber sie.
    with_external: EvaluableArchitecture

    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        cls.evaluable = get_evaluable_architecture(str(API_DIR), str(API_DIR), exclusions=("*migrations*",))
        cls.with_external = get_evaluable_architecture(
            str(API_DIR), str(API_DIR), exclusions=("*migrations*",), exclude_external_libraries=False
        )

    def assert_does_not_import(self, importer: str, importees: list[str]) -> None:
        """Kein Modul unter importer importiert eines unter importees."""
        (
            Rule()
            .modules_that().are_sub_modules_of(importer)
            .should_not().import_modules_that().are_sub_modules_of(importees)
            .assert_applies(self.evaluable)
        )

    def test_models_import_neither_domain_nor_interfaces(self) -> None:
        self.assert_does_not_import("api.models", ["api.domain", "api.interfaces"])

    def test_domain_does_not_import_interfaces(self) -> None:
        self.assert_does_not_import("api.domain", ["api.interfaces"])

    def test_interface_areas_are_independent(self) -> None:
        area: str
        for area in AREAS:
            with self.subTest(area=area):
                self.assert_does_not_import(area, [other for other in AREAS if other != area])

    def test_auth_uses_no_area(self) -> None:
        self.assert_does_not_import("api.interfaces.auth", list(AREAS))

    def test_domain_kennt_kein_http(self) -> None:
        (
            Rule()
            .modules_that().are_sub_modules_of("api.domain")
            .should_not().import_modules_that().are_sub_modules_of(HTTP_MODULES)
            .assert_applies(self.with_external)
        )

    def test_social_kennt_kein_anderes_subsystem(self) -> None:
        """
        social ist in sich abgeschlossen (ADR 3): aus api importiert es nur sich
        selbst und api.domain.errors. Was es sonst braucht, beschreibt es als
        abstrakte Klasse, die interfaces/social/ umsetzt.
        """
        # Nicht mit PyTestArch: "from api.models import Player" ist dort nicht von
        # einem erlaubten Import aus api.models.social zu unterscheiden.
        files: list[Path] = [
            *(API_DIR / "domain" / "social").rglob("*.py"), *(API_DIR / "models" / "social").rglob("*.py")
        ]
        self.assertTrue(files)
        file: Path
        for file in files:
            with self.subTest(file=str(file.relative_to(API_DIR))):
                forbidden: set[str] = {
                    name for name in _imports_from_api(file) if not SOCIAL_MAY_IMPORT.search(name)
                }
                self.assertEqual(forbidden, set())

    def test_kein_subsystem_kennt_social(self) -> None:
        """
        Dieselbe Grenze von der anderen Seite (ADR 3): kein anderes Thema der
        domain importiert social. Nur die Interface-Schicht kennt beide Seiten.
        """
        (
            Rule()
            .modules_that().have_name_matching(r"^api\.domain\.(?!social(\.|$))")
            .should_not().import_modules_that().have_name_matching(SOCIAL)
            .assert_applies(self.evaluable)
        )

    def test_public_ist_unabhaengig(self) -> None:
        """
        Der oeffentliche Lesebereich (ADR 4) und die Bereiche mit Rolle
        importieren einander nicht; was beide brauchen, gehoert nach domain/.
        """
        area: str
        for area in AREAS:
            with self.subTest(area=area):
                self.assert_does_not_import("api.interfaces.public", [area])
                self.assert_does_not_import(area, ["api.interfaces.public"])

    def test_wanted_kennt_kein_anderes_subsystem(self) -> None:
        """
        "Radish sucht" haengt an keiner anderen Komponente: aus api importiert es
        nur sich selbst und api.domain.errors.
        """
        # Nicht mit PyTestArch, aus demselben Grund wie bei social.
        files: list[Path] = [
            *(API_DIR / "domain" / "wanted").rglob("*.py"), *(API_DIR / "models" / "wanted").rglob("*.py")
        ]
        self.assertTrue(files)
        file: Path
        for file in files:
            with self.subTest(file=str(file.relative_to(API_DIR))):
                forbidden: set[str] = {
                    name for name in _imports_from_api(file) if not WANTED_MAY_IMPORT.search(name)
                }
                self.assertEqual(forbidden, set())

    def test_kein_subsystem_kennt_wanted(self) -> None:
        """Dieselbe Grenze von der anderen Seite: kein anderes Thema der domain importiert wanted."""
        (
            Rule()
            .modules_that().have_name_matching(r"^api\.domain\.(?!wanted(\.|$))")
            .should_not().import_modules_that().have_name_matching(WANTED)
            .assert_applies(self.evaluable)
        )

    def test_news_kennt_kein_anderes_subsystem(self) -> None:
        """
        Die News haengen an keiner anderen Komponente (ADR 6): aus api importieren
        sie nur sich selbst und api.domain.errors, ihre Interface-Schicht dazu HasAdminRole.
        """
        # Nicht mit PyTestArch, aus demselben Grund wie bei social.
        files: list[Path] = _files_of("news")
        self.assertTrue(files)
        file: Path
        for file in files:
            with self.subTest(file=str(file.relative_to(API_DIR))):
                allowed: re.Pattern[str] = NEWS_INTERFACES_MAY_IMPORT if _is_interface(file) else NEWS_MAY_IMPORT
                forbidden: set[str] = {name for name in _imports_from_api(file) if not allowed.search(name)}
                self.assertEqual(forbidden, set())

    def test_kein_subsystem_kennt_news(self) -> None:
        """
        Dieselbe Grenze von der anderen Seite (ADR 6): nur api.models (damit Django
        die Tabelle laedt) und die Routen importieren die News.
        """
        # Nicht mit PyTestArch: eine Regel fuer api.interfaces gilt dort auch fuer
        # das erlaubte api.interfaces.urls.
        self.assertEqual(_importers_of("news"), {"models/__init__.py", "interfaces/urls.py"})

    def test_news_haelt_die_schichten_ein(self) -> None:
        """In den News gelten dieselben Schichten wie in api (ADR 6), auch ihre domain kennt kein HTTP."""
        self.assert_does_not_import("api.models.news", ["api.domain.news", "api.interfaces.news"])
        self.assert_does_not_import("api.domain.news", ["api.interfaces.news"])
        (
            Rule()
            .modules_that().are_sub_modules_of("api.domain.news")
            .should_not().import_modules_that().are_sub_modules_of(HTTP_MODULES)
            .assert_applies(self.with_external)
        )

    def assert_legal_module_imports_only_allowed(self, module: str) -> None:
        """Keine Datei des Moduls importiert mehr aus api, als _legal_module_may_import erlaubt."""
        files: list[Path] = _files_of(module)
        self.assertTrue(files)
        file: Path
        for file in files:
            with self.subTest(file=str(file.relative_to(API_DIR))):
                allowed: re.Pattern[str] = _legal_module_may_import(module, _is_interface(file))
                forbidden: set[str] = {name for name in _imports_from_api(file) if not allowed.search(name)}
                self.assertEqual(forbidden, set())

    def test_rechtsseiten_kennen_kein_anderes_subsystem(self) -> None:
        """
        Impressum, Datenschutz und Lizenzen haengen an keiner anderen Komponente,
        auch nicht aneinander (ADR 6): aus api importieren sie nur sich selbst und
        api.domain.errors, ihre Interface-Schicht dazu HasAdminRole.
        """
        # Nicht mit PyTestArch, aus demselben Grund wie bei social.
        module: str
        for module in LEGAL_MODULES:
            self.assert_legal_module_imports_only_allowed(module)

    def test_kein_subsystem_kennt_die_rechtsseiten(self) -> None:
        """
        Dieselbe Grenze von der anderen Seite (ADR 6): nur api.models (damit Django
        die Tabellen laedt) und die Routen importieren sie.
        """
        # Nicht mit PyTestArch, aus demselben Grund wie bei den News.
        module: str
        for module in LEGAL_MODULES:
            with self.subTest(module=module):
                self.assertEqual(_importers_of(module), {"models/__init__.py", "interfaces/urls.py"})

    def test_rechtsseiten_halten_die_schichten_ein(self) -> None:
        """In jedem der drei Module gelten dieselben Schichten wie in api (ADR 6), auch ihre domain kennt kein HTTP."""
        module: str
        for module in LEGAL_MODULES:
            with self.subTest(module=module):
                domain: str = f"api.domain.{module}"
                interfaces: str = f"api.interfaces.{module}"
                self.assert_does_not_import(f"api.models.{module}", [domain, interfaces])
                self.assert_does_not_import(domain, [interfaces])
                # Nicht mit PyTestArch: "from django.http import HttpResponse" meldet es nicht.
                self.assertEqual(_http_imports(API_DIR / "domain" / module), set())


class PackageLayoutTests(SimpleTestCase):
    """Wo die Module liegen: aussen die Schicht, darunter das Modul (ADR 6)."""

    def test_api_hat_nur_die_schichten(self) -> None:
        """
        Direkt unter api/ liegen nur die Schichten und was Django dort erwartet. Ein
        Subsystem gehoert nach api/<schicht>/<modul>/, nicht nach api/<modul>/.
        """
        packages: set[str] = {init_file.parent.name for init_file in API_DIR.glob("*/__init__.py")}
        self.assertEqual(packages, {*LAYERS, *OTHER_PACKAGES})


class NotificationArchitectureTests(SimpleTestCase):
    """
    Die Grenzen der Notifications. Eine eigene Klasse, weil ArchitectureTests
    sonst zu viele Methoden haette (pylint). Ihre Schichten sichern die Regeln
    dort.
    """

    def test_notifications_kennt_kein_anderes_subsystem(self) -> None:
        """
        Die Notifications haengen an keiner anderen Komponente: aus api importieren
        sie nur sich selbst und api.domain.errors, ihre Interface-Schicht dazu
        has_player_role.
        """
        # Nicht mit PyTestArch, aus demselben Grund wie bei social.
        layer: str
        allowed: re.Pattern[str]
        for layer, allowed in (
            ("models", NOTIFICATIONS_MAY_IMPORT),
            ("domain", NOTIFICATIONS_MAY_IMPORT),
            ("interfaces", NOTIFICATIONS_INTERFACES_MAY_IMPORT),
        ):
            with self.subTest(layer=layer):
                files: list[Path] = list((API_DIR / layer / "notifications").rglob("*.py"))
                self.assertTrue(files)
                imported: set[str] = set().union(*(_imports_from_api(file) for file in files))
                self.assertEqual({name for name in imported if not allowed.search(name)}, set())

    def test_nur_interfaces_verschicken_notifications(self) -> None:
        """
        Andere Subsysteme verschicken Hinweise nur aus ihrer Interface-Schicht, damit
        ihre domain unabhaengig bleibt.
        """
        # Nicht mit PyTestArch, aus demselben Grund wie bei den News.
        importers: set[str] = _notification_importers()
        # Gegenprobe: der Test findet Importe, hier den der Route.
        self.assertIn("interfaces/routing.py", importers)
        allowed: tuple[str, ...] = ("interfaces/", "tests/", "domain/notifications/", "models/notifications/")
        self.assertEqual({name for name in importers if not name.startswith(allowed)}, set())

    def test_domain_der_notifications_kennt_kein_http(self) -> None:
        """Wie test_domain_kennt_kein_http, bemerkt aber auch "from django.http import HttpResponse"."""
        self.assertEqual(_http_imports(API_DIR / "domain" / "notifications"), set())
