"""Tests for src/evaluate_extraction.py (comparison with the expected results)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import evaluate_extraction as ev

MASTER = {
    "customers": {"12471": "Vogt Dekoration GmbH"},
    "branches": {
        43: {"name": "Niederlassung Potsdam", "street": "Brandenburger Straße",
             "house_number": "55", "postal_code": "14467", "city": "Potsdam"},
        41: {"name": "Hauptsitz", "street": "Mönckebergstraße",
             "house_number": "75", "postal_code": "20095", "city": "Hamburg"},
    },
}


def field(v):
    return {"value": v, "source_text": None, "confidence": 1}


def test_customer_short_name_counts_as_correct():
    assert ev.compare_customer("Vogt Dekoration", "12471", MASTER) == ev.CORRECT


def test_customer_other_name_is_wrong():
    assert ev.compare_customer("Eder Wohnen GmbH", "12471", MASTER) == ev.WRONG


def test_customer_without_expected_id_is_not_checkable():
    assert ev.compare_customer("Irgendwer GmbH", None, MASTER) == ev.NOT_CHECKABLE


def test_location_found_by_postal_code():
    assert ev.compare_location("Brandenburger Str. 55, 14467 Potsdam", 43, MASTER) == ev.CORRECT


def test_location_found_by_city():
    assert ev.compare_location("unsere Filiale in Potsdam", 43, MASTER) == ev.CORRECT


def test_missing_location_means_head_office():
    assert ev.compare_location(None, 41, MASTER) == ev.CORRECT
    assert ev.compare_location(None, 43, MASTER) == ev.EMPTY


def test_both_empty_counts_as_correct():
    assert ev.compare_simple(None, None) == ev.CORRECT


def test_value_where_none_expected_is_wrong():
    assert ev.compare_simple("2027-02-30", None) == ev.WRONG


def test_numbers_compare_as_numbers():
    assert ev.compare_simple(10, 10.0) == ev.CORRECT
    assert ev.compare_simple(12, 10.0) == ev.WRONG


def test_units_ignore_case():
    assert ev.compare_simple("stück", "Stück") == ev.CORRECT


def test_evaluate_counts_and_lists_deviations():
    expected = {"E-01.eml": {
        "customer_id": "12471", "branch_id": 43, "delivery_date": "2027-01-25",
        "items": [{"quantity": 10.0, "unit": "Stück"}, {"quantity": 48.0, "unit": "Stück"}],
    }}
    run = [{
        "source_file": "data/inbox/E-01.eml", "status": "extracted",
        "model": "qwen2.5:7b", "prompt_version": "order_extraction_v1", "duration_ms": 24000,
        "data": {
            "customer": field("Vogt Dekoration GmbH"),
            "delivery_date": field("2027-01-25"),
            "delivery_location": field("Brandenburger Straße 55, 14467 Potsdam"),
            "items": [
                {"product": field("Kinderschürze"), "quantity": field(10), "unit": field("Stück")},
                {"product": field("Shopper"), "quantity": field(48), "unit": field(None)},
            ],
        },
    }, {"source_file": "data/inbox/P-20.pdf", "status": "skipped", "data": None}]

    summary = ev.evaluate(run, expected, MASTER)

    assert summary["statuses"] == {"extracted": 1, "skipped": 1}
    assert summary["totals"]["Menge"][ev.CORRECT] == 2
    assert summary["totals"]["Einheit"][ev.EMPTY] == 1
    assert [d["field"] for d in summary["deviations"]] == ["Einheit"]
    assert "| Einheit | 1 | 0 | 1 | 0 | 50 % |" in ev.report(summary)
