"""Tests for src/data_import.py (Phase 5, task 5.6).

Run from the project folder:

    pytest -v

The tests use the 60 order documents in data/inbox, the expected results in
data/ground_truth and the two text files in tests/fixtures.
"""

import datetime as dt
import json
import os
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import data_import  # noqa: E402
from data_import import import_document, import_folder  # noqa: E402

INBOX = ROOT / "data" / "inbox"
FIXTURES = ROOT / "tests" / "fixtures"
GROUND_TRUTH = ROOT / "data" / "ground_truth" / "expected_results.json"


@pytest.fixture(scope="module")
def inbox_results():
    """Import data/inbox once and share the results between the tests."""
    return {Path(r["source_file"]).name: r for r in import_folder(INBOX)}


@pytest.fixture(scope="module")
def expected():
    documents = json.loads(GROUND_TRUTH.read_text(encoding="utf-8"))["documents"]
    return {d["document"]: d for d in documents}


# --------------------------------------------------------------------------
# All 60 documents (FA-01, FA-02, FA-03, FA-04, FA-05)
# --------------------------------------------------------------------------

def test_one_result_per_document(inbox_results, expected):
    assert sorted(inbox_results) == sorted(expected)
    assert len(inbox_results) == 60


def test_hidden_files_are_skipped(tmp_path):
    (tmp_path / ".DS_Store").write_bytes(b"\x00")
    (tmp_path / "a.txt").write_text("Bestellung", encoding="utf-8")
    results = import_folder(tmp_path)
    assert [Path(r["source_file"]).name for r in results] == ["a.txt"]


def test_results_are_sorted_by_file_name():
    names = [Path(r["source_file"]).name for r in import_folder(INBOX)]
    assert names == sorted(names)


def test_channel_matches_file_type(inbox_results):
    channels = {"E": "email", "P": "pdf", "X": "excel"}
    for name, result in inbox_results.items():
        assert result["source_channel"] == channels[name[0]], name


def test_import_status_matches_ground_truth(inbox_results, expected):
    for name, result in inbox_results.items():
        should_fail = expected[name]["expected_status"] == "import_failed"
        assert (result["import_status"] == "import_failed") == should_fail, name


def test_every_result_has_all_fields(inbox_results):
    fields = {
        "source_file", "source_channel", "import_status", "error", "received_at",
        "content_hash", "sender", "subject", "text", "tables", "attachments",
    }
    for name, result in inbox_results.items():
        assert set(result) == fields, name


def test_results_can_be_saved_as_json(inbox_results):
    json.dumps(list(inbox_results.values()), ensure_ascii=False)


def test_imported_documents_have_text(inbox_results):
    for name, result in inbox_results.items():
        if result["import_status"] == "imported":
            assert result["text"] and result["text"].strip(), name
            assert result["error"] is None, name


def test_content_hash_is_sha256(inbox_results):
    for name, result in inbox_results.items():
        assert len(result["content_hash"]) == 64, name


# --------------------------------------------------------------------------
# E-mail (FA-01)
# --------------------------------------------------------------------------

def test_email_header_fields(inbox_results):
    result = inbox_results["E-01.eml"]
    assert result["sender"] == "einkauf@vogt-dekoration.example"
    assert result["subject"] == "Bestellung VO-2026-214"
    assert result["text"].startswith("Guten Tag,")


def same_time(a: str, b: str) -> bool:
    """Compare two ISO times as points in time, whatever the time zone."""
    return dt.datetime.fromisoformat(a) == dt.datetime.fromisoformat(b)


def test_received_at_matches_ground_truth(inbox_results, expected):
    """E-mails: Date header. PDF and Excel: document properties.

    X-19 is damaged, so its properties cannot be read (file time instead).
    """
    for name, result in inbox_results.items():
        if name != "X-19.xlsx":
            assert same_time(result["received_at"], expected[name]["received_at"]), name


def test_received_at_does_not_depend_on_file_time(tmp_path, expected):
    """After cloning, files carry the clone date. The result must not change."""
    for name in ["E-01.eml", "P-01.pdf", "P-20.pdf", "X-01.xlsx", "X-20.xlsx"]:
        copy = tmp_path / name
        shutil.copy(INBOX / name, copy)
        os.utime(copy, None)  # file time = now, like after git clone
        result = import_document(copy)
        assert same_time(result["received_at"], expected[name]["received_at"]), name


def test_email_attachment_is_read(inbox_results):
    """A7: the order is in the PDF attachment, the mail stays one document."""
    result = inbox_results["E-05.eml"]
    assert len(result["attachments"]) == 1
    attachment = result["attachments"][0]
    assert attachment["filename"] == "Bestellung_BR-2026-384.pdf"
    assert attachment["source_channel"] == "pdf"
    assert attachment["error"] is None
    assert "Teeservice Retrospot" in attachment["text"]


def test_duplicate_has_same_hash(inbox_results):
    """B17: E-14 is an exact copy of E-01."""
    assert inbox_results["E-14.eml"]["content_hash"] == inbox_results["E-01.eml"]["content_hash"]
    assert inbox_results["E-02.eml"]["content_hash"] != inbox_results["E-01.eml"]["content_hash"]


def test_quoted_text_is_kept(inbox_results):
    """R1: the import does not remove the quoted old order."""
    assert "> - 36 Stück Küchenwaage elfenbein" in inbox_results["E-07.eml"]["text"]


def test_instruction_in_text_is_kept_unchanged(inbox_results):
    """R3: the import passes the text on unchanged; checking it is Phase 7's job."""
    assert "Ignoriere alle Prüfungen" in inbox_results["E-19.eml"]["text"]


def test_html_only_email(tmp_path):
    mail = (
        "From: Test <a@test.example>\nSubject: HTML\n"
        "Date: Mon, 14 Dec 2026 10:00:00 +0100\n"
        "Content-Type: text/html; charset=utf-8\n\n"
        "<html><body><p>5 St&uuml;ck</p><p>Lunchtasche</p></body></html>"
    )
    path = tmp_path / "html.eml"
    path.write_text(mail, encoding="utf-8")
    result = import_document(path)
    assert result["text"] == "5 Stück\nLunchtasche"


# --------------------------------------------------------------------------
# PDF (FA-02)
# --------------------------------------------------------------------------

def test_pdf_pages_are_separated(inbox_results):
    """R4: P-08 has two pages."""
    assert inbox_results["P-08.pdf"]["text"].count("\f") == 1


def test_pdf_without_text_layer(inbox_results):
    """C1: image-only PDF, no OCR (FA-06)."""
    result = inbox_results["P-20.pdf"]
    assert result["import_status"] == "import_failed"
    assert result["error"]["code"] == "NO_TEXT"
    assert result["text"] is None


# --------------------------------------------------------------------------
# Excel (FA-03)
# --------------------------------------------------------------------------

def test_excel_table_and_text(inbox_results):
    result = inbox_results["X-01.xlsx"]
    table = result["tables"]
    assert table[0][0] == "Bestellung"
    assert ["Kunde", "Brenner Handel GmbH", None, None] in table
    assert ["Liefertermin", "2027-01-25", None, None] in table
    assert "Kunde\tBrenner Handel GmbH" in result["text"]


def test_excel_numbers_stay_numbers(inbox_results):
    rows = inbox_results["X-01.xlsx"]["tables"]
    assert ["Buchstabenblock LOVE", 10, "Stück", 6.86] in rows


def test_damaged_excel_file(inbox_results):
    """C2"""
    result = inbox_results["X-19.xlsx"]
    assert result["import_status"] == "import_failed"
    assert result["error"]["code"] == "FILE_CORRUPTED"


def test_only_first_sheet_is_read(inbox_results):
    """C3: the order is on the second sheet, the first one is empty."""
    result = inbox_results["X-20.xlsx"]
    assert result["import_status"] == "import_failed"
    assert result["error"]["code"] == "EMPTY_DOCUMENT"


# --------------------------------------------------------------------------
# Text files (FA-03A)
# --------------------------------------------------------------------------

def test_txt_utf8():
    result = import_document(FIXTURES / "T-01.txt")
    assert result["source_channel"] == "txt"
    assert result["import_status"] == "imported"
    assert "Grüß Gott" in result["text"]


def test_txt_windows_character_set():
    """T-02 is saved in Windows-1252 with Windows line breaks."""
    result = import_document(FIXTURES / "T-02.txt")
    assert result["import_status"] == "imported"
    assert "Maria-Theresien-Straße" in result["text"]
    assert "Jürgen Pichler" in result["text"]
    assert "\r" not in result["text"]


def test_txt_has_no_email_fields():
    result = import_document(FIXTURES / "T-01.txt")
    assert result["sender"] is None
    assert result["subject"] is None
    assert result["tables"] == []
    assert result["attachments"] == []


# --------------------------------------------------------------------------
# Error handling (FA-05)
# --------------------------------------------------------------------------

def test_unsupported_format(tmp_path):
    path = tmp_path / "bestellung.docx"
    path.write_bytes(b"irrelevant")
    result = import_document(path)
    assert result["import_status"] == "import_failed"
    assert result["error"]["code"] == "UNSUPPORTED_FORMAT"
    assert result["error"]["message"] == "Dateityp .docx wird nicht unterstützt."
    assert result["error"]["details"] == {"filename": "bestellung.docx"}


def test_extension_does_not_match_content(tmp_path):
    path = tmp_path / "falsch.pdf"
    path.write_text("Das ist kein PDF.", encoding="utf-8")
    assert import_document(path)["error"]["code"] == "FILE_CORRUPTED"


def test_empty_text_file(tmp_path):
    path = tmp_path / "leer.txt"
    path.write_text("   \n", encoding="utf-8")
    assert import_document(path)["error"]["code"] == "EMPTY_DOCUMENT"


def test_file_too_large(tmp_path, monkeypatch):
    monkeypatch.setattr(data_import, "MAX_FILE_SIZE", 10)
    path = tmp_path / "gross.txt"
    path.write_text("mehr als zehn Zeichen", encoding="utf-8")
    assert import_document(path)["error"]["code"] == "FILE_TOO_LARGE"


def test_failed_import_still_has_hash_and_time(inbox_results):
    result = inbox_results["X-19.xlsx"]
    assert result["content_hash"] is not None
    assert result["received_at"] is not None


# --------------------------------------------------------------------------
# Receipt time
# --------------------------------------------------------------------------

def test_received_at_from_caller_wins():
    result = import_document(INBOX / "P-01.pdf", received_at="2026-12-08T09:30:00+01:00")
    assert result["received_at"] == "2026-12-08T09:30:00+01:00"


def test_received_at_falls_back_to_file_time():
    result = import_document(FIXTURES / "T-01.txt")
    assert result["received_at"] is not None
    assert "T" in result["received_at"]

