"""
Gemeinsames der Architekturtests: welche Datei was importiert, und die Regeln
dazu als Assertions. Tests stehen hier keine: jedes Subsystem hat sein eigenes
Verzeichnis, Regeln ohne Subsystem liegen in gemeinsam/.
"""

import ast
from functools import cache
from pathlib import Path

from django.test import SimpleTestCase
from pytestarch import EvaluableArchitecture, Rule, get_evaluable_architecture

# Das Paket api/ ist zugleich die Wurzel: so heissen die Module wie in den
# Importen ("api.domain..."), nicht nach dem Verzeichnis darueber.
API_DIR: Path = Path(__file__).resolve().parents[2]

# Die Schichten, auf die sich jedes Modul verteilt (ADR 6).
LAYERS: tuple[str, ...] = ("models", "domain", "interfaces")

# Was die domain-Schicht nicht kennt: sie ist HTTP-frei, Fehler wirft sie als
# DomainError (domain/errors.py), die Antwort baut interfaces/exception_handler.py.
HTTP_MODULES: tuple[str, ...] = ("rest_framework", "django.http")


@cache
def api_architecture() -> EvaluableArchitecture:
    """Die Importe unter api/ fuer PyTestArch, einmal je Testlauf eingelesen."""
    return get_evaluable_architecture(str(API_DIR), str(API_DIR), exclusions=("*migrations*",))


def imported_modules(file: Path) -> set[str]:
    """Liest, aus welchen Modulen eine Datei importiert.

    Args:
        file: Die Python-Datei.

    Returns:
        "from api.models import news" ergibt "api.models"; relative Importe
        beginnen mit einem Punkt.
    """
    tree: ast.Module = ast.parse(file.read_text(encoding="utf-8"))
    return {name for node in ast.walk(tree) for name in _modules_of(node)}


def imported_names(file: Path) -> set[str]:
    """Wie imported_modules, dazu mit Namen.

    Args:
        file: Die Python-Datei.

    Returns:
        "from api.models import news" ergibt "api.models" und "api.models.news".
    """
    tree: ast.Module = ast.parse(file.read_text(encoding="utf-8"))
    names: set[str] = {
        f"{node.module}.{alias.name}"
        for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)
        for alias in node.names
    }
    return names | imported_modules(file)


def importers_of(module: str) -> set[str]:
    """Sucht, wer ein Subsystem von aussen importiert, gleich aus welcher Schicht.

    Args:
        module: Das Subsystem, z.B. "news".

    Returns:
        Die Dateien, relativ zu api/; ohne die des Subsystems selbst und ohne Tests.
    """
    packages: tuple[str, ...] = tuple(f"api.{layer}.{module}" for layer in LAYERS)
    return {
        str(file.relative_to(API_DIR))
        for file in API_DIR.rglob("*.py")
        if _is_outside_of(file, module) and _names_in(imported_names(file), packages)
    }


def http_imports(package_dir: Path) -> set[str]:
    """Sucht Importe von HTTP_MODULES.

    Nicht mit PyTestArch: "from django.http import HttpResponse" meldet es nicht.

    Args:
        package_dir: Das Verzeichnis, samt Unterverzeichnissen.

    Returns:
        Die gefundenen Importe, leer ohne HTTP.
    """
    imported: set[str] = set().union(*(imported_names(file) for file in package_dir.rglob("*.py")))
    return _names_in(imported, HTTP_MODULES)


class ArchitectureTestCase(SimpleTestCase):
    """Basis der Architekturtests: die Regeln, die mehrere Subsysteme brauchen, als Assertions."""

    def assert_does_not_import(self, importer: str, importees: list[str]) -> None:
        """Kein Modul unter importer importiert eines unter importees."""
        (
            Rule()
            .modules_that().are_sub_modules_of(importer)
            .should_not().import_modules_that().are_sub_modules_of(importees)
            .assert_applies(api_architecture())
        )

    def assert_imports_only(self, package: str, allowed: tuple[str, ...]) -> None:
        """Prueft, dass ein Paket aus api nur Erlaubtes importiert.

        Nicht mit PyTestArch: "from api.models import Player" ist dort nicht von
        einem erlaubten Import aus api.models.social zu unterscheiden.

        Args:
            package: Das Paket ab api/, z.B. "domain/news".
            allowed: Erlaubte Module samt allem darunter, z.B. "api.domain.news".
        """
        files: list[Path] = list((API_DIR / package).rglob("*.py"))
        self.assertTrue(files, f"Keine Dateien unter {package}")
        file: Path
        for file in files:
            with self.subTest(file=str(file.relative_to(API_DIR))):
                from_api: set[str] = _imports_from_api(file)
                self.assertEqual(from_api - _names_in(from_api, allowed), set())

    def assert_no_other_domain_imports(self, module: str) -> None:
        """Kein anderes Thema der domain importiert domain oder models des Moduls."""
        (
            Rule()
            .modules_that().have_name_matching(rf"^api\.domain\.(?!{module}(\.|$))")
            .should_not().import_modules_that().have_name_matching(rf"^api\.(domain|models)\.{module}(\.|$)")
            .assert_applies(api_architecture())
        )

    def assert_keeps_layers(self, module: str) -> None:
        """Im Modul gilt models <- domain <- interfaces, und seine domain kennt kein HTTP."""
        self.assert_does_not_import(f"api.models.{module}", [f"api.domain.{module}", f"api.interfaces.{module}"])
        self.assert_does_not_import(f"api.domain.{module}", [f"api.interfaces.{module}"])
        self.assertEqual(http_imports(API_DIR / "domain" / module), set())


def _modules_of(node: ast.AST) -> list[str]:
    if isinstance(node, ast.ImportFrom):
        return ["." * node.level + (node.module or "")]
    if isinstance(node, ast.Import):
        return [alias.name for alias in node.names]
    return []


def _imports_from_api(file: Path) -> set[str]:
    # Relative Importe beginnen mit einem Punkt und zeigen ebenfalls nach api.
    return {name for name in imported_modules(file) if name.startswith((".", "api."))}


def _names_in(names: set[str], packages: tuple[str, ...]) -> set[str]:
    prefixes: tuple[str, ...] = tuple(f"{package}." for package in packages)
    return {name for name in names if f"{name}.".startswith(prefixes)}


def _is_outside_of(file: Path, module: str) -> bool:
    parts: tuple[str, ...] = file.relative_to(API_DIR).parts
    return parts[0] != "tests" and parts[1:2] != (module,)
