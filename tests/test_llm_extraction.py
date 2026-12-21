"""Tests for src/llm_extraction.py and src/schema_validation.py (Phase 6, task 6.6).

These tests do NOT need Ollama: the model's answers are replaced by prepared
answers. They check that the program handles every kind of answer correctly.
How good the model itself is, is measured separately on the 60 test documents.
"""

import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from data_import import import_document  # noqa: E402
from llm_extraction import (  # noqa: E402
    OllamaUnavailable, build_user_message, extract, load_prompt,
)
from schema_validation import inline_refs, load_schema, validate_order  # noqa: E402

INBOX = ROOT / "data" / "inbox"
CONFIG = {"OLLAMA_HOST": "http://test", "OLLAMA_MODEL": "qwen2.5:7b", "OLLAMA_TIMEOUT": "5"}


def field(value, source=None, confidence=1.0):
    return {"value": value, "source_text": source, "confidence": confidence}


GOOD_ANSWER = {
    "customer": field("Vogt Dekoration GmbH", "Vogt Dekoration GmbH"),
    "delivery_date": field("2027-01-25", "25.01.2027"),
    "delivery_location": field("Brandenburger Straße 55, 14467 Potsdam",
                               "Brandenburger Straße 55, 14467 Potsdam"),
    "items": [
        {"product": field("Kinderschürze Fairy Cake pink", "Kinderschürze Fairy Cake pink"),
         "quantity": field(10, "10"),
         "unit": field("Stück", "Stück")},
    ],
}


class FakeModel:
    """Gives prepared answers one after the other and remembers the requests."""

    def __init__(self, *answers):
        self.answers = list(answers)
        self.requests = []

    def __call__(self, messages, schema, config):
        self.requests.append({"messages": messages, "schema": schema})
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer if isinstance(answer, str) else json.dumps(answer)


@pytest.fixture(scope="module")
def e01():
    return import_document(INBOX / "E-01.eml")


# --------------------------------------------------------------------------
# Schema (task 6.5)
# --------------------------------------------------------------------------

def test_good_answer_is_valid():
    assert validate_order(GOOD_ANSWER) == []


def test_missing_values_as_null_are_valid():
    answer = json.loads(json.dumps(GOOD_ANSWER))
    answer["delivery_date"] = field(None, None, 0)
    answer["items"][0]["unit"] = field(None, None, 0)
    assert validate_order(answer) == []


def test_empty_item_list_is_valid():
    """D1: an enquiry without an order has no items."""
    answer = dict(GOOD_ANSWER, items=[])
    assert validate_order(answer) == []


@pytest.mark.parametrize("change, expected", [
    (lambda a: a.pop("customer"), "customer"),
    (lambda a: a["items"][0].pop("quantity"), "quantity"),
    (lambda a: a["delivery_date"].update(confidence=1.5), "1.5"),
    (lambda a: a["items"][0]["quantity"].update(value=[10]), "items/0/quantity/value"),
    (lambda a: a.update(price=12.5), "price"),
])
def test_broken_answers_are_found(change, expected):
    answer = json.loads(json.dumps(GOOD_ANSWER))
    change(answer)
    problems = validate_order(answer)
    assert problems
    assert any(expected in p for p in problems)


def test_schema_for_ollama_has_no_references():
    plain = json.dumps(inline_refs(load_schema()))
    assert "$ref" not in plain
    assert "$defs" not in plain
    assert '"confidence"' in plain


# --------------------------------------------------------------------------
# Prompt and message (task 6.2)
# --------------------------------------------------------------------------

def test_prompt_has_version_and_no_comments():
    version, text = load_prompt()
    assert re.fullmatch(r"order_extraction_v\d+", version)
    assert not any(line.startswith("#") for line in text.splitlines())
    assert "Erfinde nichts" in text


def test_user_message_contains_header_and_text(e01):
    message = build_user_message(e01)
    assert message.startswith("Absender: einkauf@vogt-dekoration.example")
    assert "Betreff: Bestellung VO-2026-214" in message
    assert "Kinderschürze Fairy Cake pink" in message


def test_user_message_contains_attachment():
    """A7: the order is in the PDF attached to E-05."""
    message = build_user_message(import_document(INBOX / "E-05.eml"))
    assert "--- Anhang: Bestellung_BR-2026-384.pdf ---" in message
    assert "Teeservice Retrospot" in message


# --------------------------------------------------------------------------
# Extraction (tasks 6.3 and 6.4)
# --------------------------------------------------------------------------

def test_good_answer_is_extracted(e01):
    model = FakeModel(GOOD_ANSWER)
    result = extract(e01, call=model, config=CONFIG)
    assert result["status"] == "extracted"
    assert result["attempts"] == 1
    assert result["data"] == GOOD_ANSWER
    assert result["prompt_version"] == load_prompt()[0]
    assert result["model"] == "qwen2.5:7b"


def test_request_has_system_prompt_and_schema(e01):
    model = FakeModel(GOOD_ANSWER)
    extract(e01, call=model, config=CONFIG)
    request = model.requests[0]
    assert [m["role"] for m in request["messages"]] == ["system", "user"]
    assert "Erfinde nichts" in request["messages"][0]["content"]
    assert "$ref" not in json.dumps(request["schema"])


def test_retry_after_broken_answer(e01):
    model = FakeModel({"customer": "falsch"}, GOOD_ANSWER)
    result = extract(e01, call=model, config=CONFIG)
    assert result["status"] == "extracted"
    assert result["attempts"] == 2


def test_retry_after_text_instead_of_json(e01):
    model = FakeModel("Hier ist das JSON: {", GOOD_ANSWER)
    result = extract(e01, call=model, config=CONFIG)
    assert result["status"] == "extracted"
    assert result["attempts"] == 2


def test_two_broken_answers_fail(e01):
    model = FakeModel({"customer": "falsch"}, "kein JSON")
    result = extract(e01, call=model, config=CONFIG)
    assert result["status"] == "extraction_failed"
    assert result["data"] is None
    assert result["problems"]


def test_ollama_not_running(e01):
    model = FakeModel(OllamaUnavailable("Connection refused"))
    result = extract(e01, call=model, config=CONFIG)
    assert result["status"] == "ollama_unavailable"
    assert "Connection refused" in result["problems"][0]


def test_failed_import_is_skipped():
    """C1: nothing to read in an image-only PDF, so the model is not asked."""
    model = FakeModel()
    result = extract(import_document(INBOX / "P-20.pdf"), call=model, config=CONFIG)
    assert result["status"] == "skipped"
    assert model.requests == []
