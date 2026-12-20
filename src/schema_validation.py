"""Check the structure of the language model's answer (Phase 6, task 6.5).

The answer must follow schemas/order_schema.json: every field has a value,
the text it came from and a confidence between 0 and 1.

This module checks the FORM only (types, required fields, ranges).
Whether the content is plausible (dates, quantities, known articles)
is checked later in Phase 7.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parent.parent
SCHEMA_FILE = ROOT / "schemas" / "order_schema.json"


def load_schema(path: Path = SCHEMA_FILE) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def validate_order(data, schema: dict | None = None) -> list[str]:
    """Return a list of problems; an empty list means the answer is valid."""
    schema = schema or load_schema()
    validator = Draft202012Validator(schema)
    problems = []
    for error in sorted(validator.iter_errors(data), key=lambda e: list(e.absolute_path)):
        where = "/".join(str(p) for p in error.absolute_path) or "(gesamt)"
        problems.append(f"{where}: {error.message}")
    return problems


def is_valid(data, schema: dict | None = None) -> bool:
    return not validate_order(data, schema)


def inline_refs(schema: dict) -> dict:
    """Replace every {"$ref": "#/$defs/..."} by its definition.

    Ollama turns the schema into rules for the model; a plain schema without
    references is the safest form for that.
    """
    schema = copy.deepcopy(schema)
    definitions = schema.pop("$defs", {})

    def resolve(node):
        if isinstance(node, dict):
            ref = node.get("$ref")
            if isinstance(ref, str) and ref.startswith("#/$defs/"):
                return resolve(copy.deepcopy(definitions[ref.split("/")[-1]]))
            return {key: resolve(value) for key, value in node.items()}
        if isinstance(node, list):
            return [resolve(item) for item in node]
        return node

    resolved = resolve(schema)
    for key in ("$schema", "$id", "title", "description"):
        resolved.pop(key, None)
    return resolved
