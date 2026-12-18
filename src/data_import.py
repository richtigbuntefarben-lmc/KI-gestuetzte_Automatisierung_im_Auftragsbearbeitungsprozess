"""Import of order documents (Phase 5, module 1).

Reads e-mails (.eml), text files (.txt), PDFs (.pdf) and Excel files (.xlsx)
and turns each one into the same JSON-ready dictionary, as described in
docs/import-interface.md.

The import does NOT interpret anything: it does not look for customers,
articles, quantities or dates, and it does not correct or add information.
It only reads what is in the file.

Usage from the terminal (inside the project folder):

    python src/data_import.py data/inbox
    python src/data_import.py data/inbox --out import_results.json
"""

from __future__ import annotations

import argparse
import datetime as dt
import email
import hashlib
import io
import json
import sys
from email import policy
from email.utils import parseaddr, parsedate_to_datetime
from html.parser import HTMLParser
from pathlib import Path

import openpyxl
import pypdf

# --------------------------------------------------------------------------
# Settings
# --------------------------------------------------------------------------

# File extension -> source_channel
SUPPORTED_FORMATS = {
    ".eml": "email",
    ".txt": "txt",
    ".pdf": "pdf",
    ".xlsx": "excel",
}

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB

# The first bytes of a file show its real format ("magic number").
# E-mails and text files have no fixed start, so they are not checked.
FILE_SIGNATURES = {
    ".pdf": b"%PDF",
    ".xlsx": b"PK\x03\x04",  # an .xlsx file is a ZIP archive
}

TEXT_ENCODINGS = ("utf-8-sig", "cp1252")  # utf-8-sig also removes a BOM

PAGE_SEPARATOR = "\f"  # form feed between PDF pages

ERROR_MESSAGES = {
    "UNSUPPORTED_FORMAT": "Dateityp {suffix} wird nicht unterstützt.",
    "FILE_TOO_LARGE": "Die Datei ist größer als 10 MB.",
    "FILE_CORRUPTED": "Die Datei ist beschädigt oder kann nicht geöffnet werden.",
    "NO_TEXT": "Die PDF-Datei enthält keinen lesbaren Text.",
    "EMPTY_DOCUMENT": "Die Datei enthält keinen Inhalt.",
}


class DocumentError(Exception):
    """A document cannot be read. `code` is one of ERROR_MESSAGES."""

    def __init__(self, code: str, **details: str) -> None:
        super().__init__(code)
        self.code = code
        self.details = details


# --------------------------------------------------------------------------
# Public functions
# --------------------------------------------------------------------------

def import_document(path: str | Path, received_at: str | None = None) -> dict:
    """Import one file and return the result described in import-interface.md.

    received_at: receipt time in ISO 8601, if the caller knows it
    (e.g. n8n, which sees when the file arrives). If it is not given,
    the Date header (e-mail), the document properties (PDF, Excel) or
    the file's modification time is used, in this order.
    """
    path = Path(path)
    suffix = path.suffix.lower()
    result = _empty_result(path, SUPPORTED_FORMATS.get(suffix))

    try:
        if suffix not in SUPPORTED_FORMATS:
            raise DocumentError("UNSUPPORTED_FORMAT", suffix=suffix or "(ohne Endung)")
        if path.stat().st_size > MAX_FILE_SIZE:
            raise DocumentError("FILE_TOO_LARGE")

        data = path.read_bytes()
        result["content_hash"] = hashlib.sha256(data).hexdigest()
        result["received_at"] = _document_time(data, suffix)

        content = _read_content(data, suffix)
        result.update(content)
        result["import_status"] = "imported"

    except DocumentError as err:
        result["import_status"] = "import_failed"
        result["error"] = _error_object(err, path)
        result["text"] = None
        result["tables"] = []
        result["attachments"] = []

    # Order of precedence for the receipt time:
    # caller > e-mail header or document properties > file time
    if received_at:
        result["received_at"] = received_at
    elif not result["received_at"]:
        result["received_at"] = _file_time(path)

    return result


def import_folder(folder: str | Path) -> list[dict]:
    """Import every file in a folder, sorted by file name.

    Hidden files such as .DS_Store or .gitkeep are skipped.
    A file that cannot be read does not stop the import of the others.
    """
    folder = Path(folder)
    files = sorted(
        p for p in folder.iterdir()
        if p.is_file() and not p.name.startswith(".")
    )
    return [import_document(p) for p in files]


# --------------------------------------------------------------------------
# Reading the different formats
# --------------------------------------------------------------------------

def _read_content(data: bytes, suffix: str) -> dict:
    """Check the file signature and call the matching reader."""
    signature = FILE_SIGNATURES.get(suffix)
    if signature and not data.startswith(signature):
        raise DocumentError("FILE_CORRUPTED")

    readers = {
        ".eml": _read_email,
        ".txt": _read_txt,
        ".pdf": _read_pdf,
        ".xlsx": _read_excel,
    }
    return readers[suffix](data)


def _read_txt(data: bytes) -> dict:
    text = _decode(data)
    if not text.strip():
        raise DocumentError("EMPTY_DOCUMENT")
    return {"text": text}


def _read_pdf(data: bytes) -> dict:
    try:
        reader = pypdf.PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise DocumentError("FILE_CORRUPTED")
        pages = [page.extract_text() or "" for page in reader.pages]
    except DocumentError:
        raise
    except Exception:  # pypdf raises many different errors for broken files
        raise DocumentError("FILE_CORRUPTED")

    if not any(page.strip() for page in pages):
        raise DocumentError("NO_TEXT")
    text = PAGE_SEPARATOR.join(_normalise_newlines(page) for page in pages)
    return {"text": text}


def _read_excel(data: bytes) -> dict:
    try:
        workbook = openpyxl.load_workbook(io.BytesIO(data), data_only=True, read_only=True)
        sheet = workbook.worksheets[0]  # only the first sheet is read
        rows = [list(row) for row in sheet.iter_rows(values_only=True)]
        workbook.close()
    except Exception:  # broken ZIP, password protection, missing parts ...
        raise DocumentError("FILE_CORRUPTED")

    table = _trim_table([[_cell_value(v) for v in row] for row in rows])
    if not table:
        raise DocumentError("EMPTY_DOCUMENT")

    lines = []
    for row in table:
        line = "\t".join("" if v is None else str(v) for v in row).rstrip("\t")
        if line:
            lines.append(line)
    return {"text": "\n".join(lines), "tables": table}


def _read_email(data: bytes) -> dict:
    try:
        message = email.message_from_bytes(data, policy=policy.default)
    except Exception:
        raise DocumentError("FILE_CORRUPTED")

    content = {
        "sender": parseaddr(str(message.get("From", "")))[1] or None,
        "subject": str(message["Subject"]) if message["Subject"] else None,
        "received_at": _email_date(message),
        "text": _email_body(message),
        "attachments": [_read_attachment(part) for part in message.iter_attachments()],
    }
    if not content["text"] and not content["attachments"]:
        raise DocumentError("EMPTY_DOCUMENT")
    return content


def _read_attachment(part) -> dict:
    """Read one e-mail attachment with the same readers as for files."""
    filename = part.get_filename() or "(ohne Namen)"
    suffix = Path(filename).suffix.lower()
    attachment = {
        "filename": filename,
        "source_channel": SUPPORTED_FORMATS.get(suffix),
        "text": None,
        "tables": [],
        "error": None,
    }
    try:
        if suffix not in SUPPORTED_FORMATS or suffix == ".eml":
            raise DocumentError("UNSUPPORTED_FORMAT", suffix=suffix or "(ohne Endung)")
        data = part.get_payload(decode=True) or b""
        if len(data) > MAX_FILE_SIZE:
            raise DocumentError("FILE_TOO_LARGE")
        content = _read_content(data, suffix)
        attachment["text"] = content.get("text")
        attachment["tables"] = content.get("tables", [])
    except DocumentError as err:
        attachment["error"] = _error_object(err, Path(filename))
    return attachment


# --------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------

def _empty_result(path: Path, channel: str | None) -> dict:
    """All fields of the result, in the order of import-interface.md."""
    return {
        "source_file": _relative_path(path),
        "source_channel": channel,
        "import_status": None,
        "error": None,
        "received_at": None,
        "content_hash": None,
        "sender": None,
        "subject": None,
        "text": None,
        "tables": [],
        "attachments": [],
    }


def _error_object(err: DocumentError, path: Path) -> dict:
    """Error in the common format of interfaces.md, section 2."""
    return {
        "code": err.code,
        "message": ERROR_MESSAGES[err.code].format(**err.details),
        "details": {"filename": path.name},
    }


def _relative_path(path: Path) -> str:
    """Path relative to the current folder (normally the project folder)."""
    try:
        return path.resolve().relative_to(Path.cwd()).as_posix()
    except ValueError:
        return path.as_posix()


def _file_time(path: Path) -> str | None:
    """Modification time of the file as ISO 8601 with time zone."""
    try:
        stamp = path.stat().st_mtime
    except OSError:
        return None
    return dt.datetime.fromtimestamp(stamp).astimezone().isoformat(timespec="seconds")


def _document_time(data: bytes, suffix: str) -> str | None:
    """Creation time stored inside a PDF or Excel file, or None.

    Git does not keep file times, so the test documents carry their receipt
    time in their properties (see src/generate_orders.py). Unreadable files
    simply give None.
    """
    try:
        if suffix == ".pdf":
            created = pypdf.PdfReader(io.BytesIO(data)).metadata.creation_date
        elif suffix == ".xlsx":
            workbook = openpyxl.load_workbook(io.BytesIO(data), read_only=True)
            created = workbook.properties.created
            workbook.close()
            if created is not None and created.tzinfo is None:
                created = created.replace(tzinfo=dt.timezone.utc)  # stored as UTC
        else:
            return None
    except Exception:
        return None
    if created is None:
        return None
    return created.astimezone().isoformat(timespec="seconds")


def _decode(data: bytes) -> str:
    """Decode text: UTF-8 first, then the Windows character set."""
    for encoding in TEXT_ENCODINGS:
        try:
            return _normalise_newlines(data.decode(encoding))
        except UnicodeDecodeError:
            continue
    raise DocumentError("FILE_CORRUPTED")


def _normalise_newlines(text: str) -> str:
    """Windows (\\r\\n) and old Mac (\\r) line breaks become \\n."""
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _email_date(message) -> str | None:
    try:
        return parsedate_to_datetime(message["Date"]).isoformat()
    except (TypeError, ValueError):
        return None


def _email_body(message) -> str | None:
    """Plain text of the message; for HTML-only mails the text without tags."""
    body = message.get_body(preferencelist=("plain", "html"))
    if body is None:
        return None
    try:
        content = body.get_content()
    except (LookupError, UnicodeDecodeError):
        content = _decode(body.get_payload(decode=True) or b"")
    if body.get_content_type() == "text/html":
        content = _html_to_text(content)
    content = _normalise_newlines(content)
    return content if content.strip() else None


class _TextFromHtml(HTMLParser):
    """Collects the visible text of an HTML mail."""

    BLOCK_TAGS = {"p", "div", "br", "tr", "li", "h1", "h2", "h3", "table"}

    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self._skip = False

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self._skip = True
        if tag in self.BLOCK_TAGS:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self._skip = False

    def handle_data(self, data):
        if not self._skip:
            self.parts.append(data)


def _html_to_text(html: str) -> str:
    parser = _TextFromHtml()
    parser.feed(html)
    lines = [line.strip() for line in "".join(parser.parts).splitlines()]
    return "\n".join(line for line in lines if line)


def _cell_value(value):
    """Excel cell -> JSON value. Dates become ISO text, numbers stay numbers."""
    if isinstance(value, dt.datetime):
        if value.time() == dt.time(0, 0):
            return value.date().isoformat()
        return value.isoformat()
    if isinstance(value, (dt.date, dt.time)):
        return value.isoformat()
    if isinstance(value, str):
        value = value.strip()
        return value or None
    return value


def _trim_table(rows: list[list]) -> list[list]:
    """Remove empty rows and columns at the edges; empty cells inside stay None."""
    filled = [
        (r, c) for r, row in enumerate(rows) for c, v in enumerate(row) if v is not None
    ]
    if not filled:
        return []
    first_row = min(r for r, _ in filled)
    last_row = max(r for r, _ in filled)
    first_col = min(c for _, c in filled)
    last_col = max(c for _, c in filled)
    table = []
    for row in rows[first_row:last_row + 1]:
        row = row + [None] * (last_col + 1 - len(row))
        table.append(row[first_col:last_col + 1])
    return table


# --------------------------------------------------------------------------
# Command line
# --------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Bestelldokumente einlesen.")
    parser.add_argument("path", help="Datei oder Ordner, z. B. data/inbox")
    parser.add_argument("--out", help="Ergebnisse zusätzlich als JSON-Datei speichern")
    args = parser.parse_args(argv)

    target = Path(args.path)
    results = import_folder(target) if target.is_dir() else [import_document(target)]

    for r in results:
        name = Path(r["source_file"]).name
        if r["import_status"] == "imported":
            info = f"{len(r['text'] or ''):>6} Zeichen"
            if r["attachments"]:
                info += f", {len(r['attachments'])} Anhang"
        else:
            info = r["error"]["code"]
        print(f"{name:<14} {r['source_channel'] or '-':<6} {r['import_status']:<14} {info}")

    failed = sum(r["import_status"] == "import_failed" for r in results)
    print(f"\n{len(results)} Dateien, {len(results) - failed} eingelesen, {failed} fehlgeschlagen")

    if args.out:
        Path(args.out).write_text(
            json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(f"Ergebnisse gespeichert in {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
