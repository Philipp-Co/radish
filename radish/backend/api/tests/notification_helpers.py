"""Helfer fuer die Tests der Hinweise: das Schema, gegen das ihr payload geprueft wird."""

import json
from pathlib import Path

import jsonschema
from django.conf import settings

SCHEMA_DIR: Path = settings.BASE_DIR / "schema"


def payload_validator() -> jsonschema.Draft202012Validator:
    """Liefert den Pruefer fuer den ausgepackten payload eines Hinweises."""
    schema: dict[str, object] = json.loads((SCHEMA_DIR / "notification-payload.schema.json").read_text())
    jsonschema.Draft202012Validator.check_schema(schema)
    return jsonschema.Draft202012Validator(schema)
