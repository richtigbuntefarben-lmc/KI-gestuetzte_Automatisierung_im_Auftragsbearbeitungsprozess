"""Compare a run of the language model with the expected results (Phase 6).

Reads the file written by
    python src/llm_extraction.py data/inbox --out extraction_run_v1.json
and compares each readable test order with data/ground_truth/expected_results.json.

Checked per order: customer, delivery date, delivery location, number of
items, and per item quantity and unit. Article numbers are not checked here,
because matching to the article master data only happens in Phase 7.

Usage:
    python src/evaluate_extraction.py extraction_run_v1.json

The report is printed as Markdown tables, so it can be pasted into the docs.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXPECTED_FILE = ROOT / "data" / "ground_truth" / "expected_results.json"
MASTER_DIR = ROOT / "data" / "master_data"

FIELDS = ["Kunde", "Liefertermin", "Lieferort", "Anzahl Positionen", "Menge", "Einheit"]

# Outcome of one comparison
CORRECT = "richtig"
WRONG = "abweichend"
EMPTY = "leer"            # model returned null, although a value was expected
NOT_CHECKABLE = "nicht prüfbar"


# --------------------------------------------------------------------------
# Loading
# --------------------------------------------------------------------------

def load_expected(path: Path = EXPECTED_FILE) -> dict[str, dict]:
    """Expected results keyed by file name, e.g. 'E-01.eml'."""
    data = json.loads(path.read_text(encoding="utf-8"))
    return {doc["document"]: doc for doc in data["documents"]}


def load_master_data(folder: Path = MASTER_DIR) -> dict:
    """Customer names and branch addresses needed for the comparison."""
    def rows(name):
        with open(folder / name, encoding="utf-8", newline="") as handle:
            return list(csv.DictReader(handle))

    postal = {r["postal_area_id"]: r for r in rows("postal_areas.csv")}
    branches = {}
    for r in rows("customer_branches.csv"):
        area = postal.get(r["postal_area_id"], {})
        branches[int(r["branch_id"])] = {
            "name": r["name"],
            "street": r["street"],
            "house_number": r["house_number"],
            "postal_code": area.get("postal_code", ""),
            "city": area.get("city", ""),
        }
    customers = {r["customer_id"]: r["name"] for r in rows("customers.csv")}
    return {"customers": customers, "branches": branches}


# --------------------------------------------------------------------------
# Comparison helpers
# --------------------------------------------------------------------------

def value(field: dict | None):
    """The value of one extracted field, or None."""
    return field.get("value") if isinstance(field, dict) else None


def simplify(text) -> str:
    """Lower case, letters and digits only, single spaces."""
    text = re.sub(r"[^\w]+", " ", str(text).casefold())
    return " ".join(text.split())


def compare_customer(extracted, customer_id, master) -> str:
    if customer_id is None:
        return NOT_CHECKABLE          # unknown or unconfirmed customer by design
    if extracted is None:
        return EMPTY
    expected = simplify(master["customers"].get(str(customer_id), ""))
    found = simplify(extracted)
    # "Vogt Dekoration" for "Vogt Dekoration GmbH" counts as correct
    return CORRECT if expected and (expected in found or found in expected) else WRONG


def compare_location(extracted, branch_id, master) -> str:
    if branch_id is None:
        return NOT_CHECKABLE          # several or unknown locations by design
    branch = master["branches"].get(int(branch_id))
    if branch is None:
        return NOT_CHECKABLE
    if extracted is None:
        # no separate delivery address in the text means delivery to head office
        return CORRECT if branch["name"] == "Hauptsitz" else EMPTY
    found = simplify(extracted)
    # postal code, street or city, e.g. "unsere Filiale in Düsseldorf"
    hints = [simplify(branch["postal_code"]), simplify(branch["street"]), simplify(branch["city"])]
    return CORRECT if any(h and h in found for h in hints) else WRONG


def compare_simple(extracted, expected) -> str:
    """Date, quantity and unit: both empty counts as correct."""
    if expected is None:
        return CORRECT if extracted is None else WRONG
    if extracted is None:
        return EMPTY
    if isinstance(expected, (int, float)):
        try:
            return CORRECT if float(extracted) == float(expected) else WRONG
        except (TypeError, ValueError):
            return WRONG
    return CORRECT if simplify(extracted) == simplify(expected) else WRONG


# --------------------------------------------------------------------------
# Evaluation
# --------------------------------------------------------------------------

def evaluate_document(result: dict, expected: dict, master: dict) -> list[dict]:
    """One line per compared field, with outcome and both values."""
    data = result.get("data") or {}
    lines = []

    def add(field, outcome, found, wanted, position=None):
        lines.append({"field": field, "outcome": outcome, "found": found,
                      "expected": wanted, "position": position})

    found = value(data.get("customer"))
    wanted = expected.get("customer_id")
    add("Kunde", compare_customer(found, wanted, master), found,
        master["customers"].get(str(wanted)) if wanted else None)

    found = value(data.get("delivery_date"))
    add("Liefertermin", compare_simple(found, expected.get("delivery_date")),
        found, expected.get("delivery_date"))

    found = value(data.get("delivery_location"))
    branch_id = expected.get("branch_id")
    branch = master["branches"].get(int(branch_id)) if branch_id else None
    add("Lieferort", compare_location(found, branch_id, master), found,
        f'{branch["street"]} {branch["house_number"]}, {branch["postal_code"]} {branch["city"]}' if branch else None)

    items = data.get("items") or []
    wanted_items = expected.get("items") or []
    add("Anzahl Positionen",
        CORRECT if len(items) == len(wanted_items) else WRONG,
        len(items), len(wanted_items))

    # items are compared in the order of the text
    for number, (item, wanted_item) in enumerate(zip(items, wanted_items), start=1):
        add("Menge", compare_simple(value(item.get("quantity")), wanted_item.get("quantity")),
            value(item.get("quantity")), wanted_item.get("quantity"), number)
        add("Einheit", compare_simple(value(item.get("unit")), wanted_item.get("unit")),
            value(item.get("unit")), wanted_item.get("unit"), number)
    return lines


def evaluate(results: list[dict], expected: dict[str, dict], master: dict) -> dict:
    """Totals per field, deviations per document and run statistics."""
    totals = {f: {CORRECT: 0, WRONG: 0, EMPTY: 0, NOT_CHECKABLE: 0} for f in FIELDS}
    deviations = []
    statuses: dict[str, int] = {}
    durations = []

    for result in results:
        name = Path(result["source_file"]).name
        statuses[result["status"]] = statuses.get(result["status"], 0) + 1
        if result["status"] != "extracted":
            continue
        if result.get("duration_ms"):
            durations.append(result["duration_ms"] / 1000)
        if name not in expected:
            continue
        for line in evaluate_document(result, expected[name], master):
            totals[line["field"]][line["outcome"]] += 1
            if line["outcome"] in (WRONG, EMPTY):
                deviations.append({"document": name, **line})

    first = results[0] if results else {}
    return {
        "model": first.get("model"),
        "prompt_version": first.get("prompt_version"),
        "statuses": statuses,
        "durations": durations,
        "totals": totals,
        "deviations": deviations,
    }


# --------------------------------------------------------------------------
# Report
# --------------------------------------------------------------------------

def rate(counts: dict) -> str:
    checked = counts[CORRECT] + counts[WRONG] + counts[EMPTY]
    return f"{100 * counts[CORRECT] / checked:.0f} %" if checked else "–"


def report(summary: dict) -> str:
    out = [f"Modell: {summary['model']}, Prompt: {summary['prompt_version']}", ""]

    out += ["| Status | Anzahl |", "|---|---|"]
    out += [f"| {s} | {n} |" for s, n in sorted(summary["statuses"].items())]

    d = summary["durations"]
    if d:
        out += ["", f"Dauer je Bestellung: Median {statistics.median(d):.1f} s, "
                    f"höchstens {max(d):.1f} s, gesamt {sum(d) / 60:.1f} Min."]

    out += ["", "| Feld | richtig | abweichend | leer | nicht prüfbar | Quote |",
            "|---|---|---|---|---|---|"]
    for field, c in summary["totals"].items():
        out.append(f"| {field} | {c[CORRECT]} | {c[WRONG]} | {c[EMPTY]} "
                   f"| {c[NOT_CHECKABLE]} | {rate(c)} |")
    all_counts = {k: sum(c[k] for c in summary["totals"].values())
                  for k in (CORRECT, WRONG, EMPTY, NOT_CHECKABLE)}
    out.append(f"| **alle Felder** | {all_counts[CORRECT]} | {all_counts[WRONG]} "
               f"| {all_counts[EMPTY]} | {all_counts[NOT_CHECKABLE]} | {rate(all_counts)} |")

    if summary["deviations"]:
        out += ["", "| Dokument | Feld | Pos. | Modell | Soll | Ergebnis |",
                "|---|---|---|---|---|---|"]
        for x in summary["deviations"]:
            out.append(f"| {x['document']} | {x['field']} | {x['position'] or ''} "
                       f"| {x['found']} | {x['expected']} | {x['outcome']} |")
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Lauf des Sprachmodells mit den Soll-Ergebnissen vergleichen.")
    parser.add_argument("run", help="Ergebnisdatei von llm_extraction.py, z. B. extraction_run_v1.json")
    args = parser.parse_args(argv)

    results = json.loads(Path(args.run).read_text(encoding="utf-8"))
    print(report(evaluate(results, load_expected(), load_master_data())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
