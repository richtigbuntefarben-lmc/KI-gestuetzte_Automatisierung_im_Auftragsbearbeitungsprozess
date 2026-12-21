"""Extract order data with the local language model (Phase 6, tasks 6.3 and 6.4).

Takes the result of the import (src/data_import.py), sends the text to
Qwen 2.5 via Ollama and returns structured order data as described in
docs/interfaces.md, section 5.

The model gets the instructions from prompts/order_extraction.txt and the
answer format from schemas/order_schema.json. Ollama forces the answer into
that format; afterwards src/schema_validation.py checks it again.

Usage from the terminal (inside the project folder, Ollama must be running):

    python src/llm_extraction.py data/inbox/E-01.eml
    python src/llm_extraction.py data/inbox --out extraction_results.json
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from data_import import import_document, import_folder  # noqa: E402
from schema_validation import inline_refs, load_schema, validate_order  # noqa: E402

PROMPT_FILE = ROOT / "prompts" / "order_extraction.txt"
ENV_FILE = ROOT / ".env"

DEFAULTS = {
    "OLLAMA_HOST": "http://localhost:11434",
    "OLLAMA_MODEL": "qwen2.5:7b",
    "OLLAMA_TIMEOUT": "180",
}
MAX_ATTEMPTS = 2       # one retry if the answer breaks the schema (interfaces.md 5.4)
CONTEXT_LENGTH = 8192  # tokens the model reads at once; long orders need more than the default


# --------------------------------------------------------------------------
# Settings, prompt and schema
# --------------------------------------------------------------------------

def settings() -> dict[str, str]:
    """Defaults, overwritten by .env, overwritten by environment variables."""
    values = dict(DEFAULTS)
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                if key.strip() in DEFAULTS:
                    values[key.strip()] = value.strip().strip('"').strip("'")
    for key in DEFAULTS:
        if os.environ.get(key):
            values[key] = os.environ[key]
    return values


def load_prompt(path: Path = PROMPT_FILE) -> tuple[str, str]:
    """Return (version, instructions). Lines starting with # are comments."""
    version = "unknown"
    lines = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("#"):
            if line.lower().startswith("# version:"):
                version = line.split(":", 1)[1].strip()
            continue
        lines.append(line)
    return version, "\n".join(lines).strip()


def build_user_message(document: dict) -> str:
    """Turn one import result into the text the model reads."""
    head = []
    if document.get("sender"):
        head.append(f"Absender: {document['sender']}")
    if document.get("subject"):
        head.append(f"Betreff: {document['subject']}")
    if document.get("received_at"):
        head.append(f"Eingang: {document['received_at']}")
    parts = ["\n".join(head)] if head else []
    parts.append(document.get("text") or "")
    for attachment in document.get("attachments", []):
        if attachment.get("text"):
            parts.append(f"--- Anhang: {attachment['filename']} ---\n{attachment['text']}")
    return "\n\n".join(p for p in parts if p).strip()


# --------------------------------------------------------------------------
# Talking to Ollama
# --------------------------------------------------------------------------

class OllamaUnavailable(Exception):
    """Ollama does not answer (not started, wrong address, timeout)."""


def call_ollama(messages: list[dict], schema: dict, config: dict) -> str:
    """Send one chat request and return the model's answer text."""
    body = {
        "model": config["OLLAMA_MODEL"],
        "messages": messages,
        "format": schema,
        "stream": False,
        "options": {"temperature": 0, "num_ctx": CONTEXT_LENGTH},
    }
    request = urllib.request.Request(
        config["OLLAMA_HOST"].rstrip("/") + "/api/chat",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=float(config["OLLAMA_TIMEOUT"])) as response:
            answer = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, ConnectionError) as err:
        raise OllamaUnavailable(str(err)) from err
    return answer["message"]["content"]


# --------------------------------------------------------------------------
# Extraction
# --------------------------------------------------------------------------

def extract(document: dict, call=call_ollama, config: dict | None = None) -> dict:
    """Extract order data from one import result.

    Returns a dictionary with status, the data (or None) and how it went:
      extracted          answer follows the schema
      extraction_failed  answer broke the schema twice
      skipped            the document could not be imported (nothing to read)
      ollama_unavailable Ollama did not answer
    """
    config = config or settings()
    version, instructions = load_prompt()
    result = {
        "source_file": document.get("source_file"),
        "status": None,
        "model": config["OLLAMA_MODEL"],
        "prompt_version": version,
        "attempts": 0,
        "duration_ms": None,
        "data": None,
        "problems": [],
    }
    if document.get("import_status") != "imported":
        result["status"] = "skipped"
        return result

    schema = load_schema()
    messages = [
        {"role": "system", "content": instructions},
        {"role": "user", "content": build_user_message(document)},
    ]
    started = time.monotonic()
    try:
        for attempt in range(1, MAX_ATTEMPTS + 1):
            result["attempts"] = attempt
            answer = call(messages, inline_refs(schema), config)
            try:
                data = json.loads(answer)
            except json.JSONDecodeError as err:
                result["problems"] = [f"Kein gültiges JSON: {err}"]
                continue
            problems = validate_order(data, schema)
            if not problems:
                result["status"] = "extracted"
                result["data"] = data
                result["problems"] = []
                break
            result["problems"] = problems
        else:
            result["status"] = "extraction_failed"
    except OllamaUnavailable as err:
        result["status"] = "ollama_unavailable"
        result["problems"] = [f"Ollama nicht erreichbar: {err}"]
    result["duration_ms"] = round((time.monotonic() - started) * 1000)
    return result


# --------------------------------------------------------------------------
# Command line
# --------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Bestelldaten mit dem Sprachmodell auslesen.")
    parser.add_argument("path", help="Datei oder Ordner, z. B. data/inbox/E-01.eml")
    parser.add_argument("--out", help="Ergebnisse zusätzlich als JSON-Datei speichern")
    args = parser.parse_args(argv)

    target = Path(args.path)
    documents = import_folder(target) if target.is_dir() else [import_document(target)]
    results = []
    for document in documents:
        result = extract(document)
        results.append(result)
        name = Path(result["source_file"]).name
        items = len(result["data"]["items"]) if result["data"] else "-"
        seconds = (result["duration_ms"] or 0) / 1000
        print(f"{name:<12} {result['status']:<19} Positionen: {items:<3} {seconds:5.1f} s")
        if result["status"] == "ollama_unavailable":
            print("Ollama läuft nicht. Starte die App Ollama und versuche es erneut.")
            return 1

    if len(results) == 1 and results[0]["data"]:
        print(json.dumps(results[0]["data"], ensure_ascii=False, indent=2))
    if args.out:
        Path(args.out).write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Ergebnisse gespeichert in {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
