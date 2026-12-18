# Importschnittstelle und JSON-Zwischenformat

Dieses Dokument legt fest, was der Import (Modul 1) aus einem Bestelldokument liest und in welcher Form er das Ergebnis weitergibt. Es ergänzt Abschnitt 3 „S1 – Bestelleingang und Rohdaten“ in `interfaces.md`.

Anforderungen: FA-01, FA-02, FA-03, FA-03A, FA-04, FA-05

## 1. Aufgabe des Imports

Der Import liest ein Dokument ein und gibt seinen lesbaren Inhalt unverändert in einem einheitlichen JSON-Format weiter. Er **interpretiert nichts**: Er erkennt keine Kunden, Artikel, Mengen oder Termine und korrigiert oder ergänzt keine Angaben. Das übernehmen die KI-Extraktion (Phase 6) und die Bereinigung und Prüfung (Phase 7).

| Der Import … | Der Import … nicht |
|---|---|
| erkennt das Dateiformat | erkennt Kunde, Artikel, Menge, Liefertermin |
| liest Text und Tabellen aus | korrigiert Tippfehler oder Formate |
| liest Absender, Betreff und Eingangszeit | entfernt zitierten Text oder verdächtige Anweisungen |
| berechnet den Fingerabdruck der Datei | entscheidet, ob es eine Duplikat- oder Ergänzungsbestellung ist |
| meldet nicht lesbare Dateien | |

## 2. Unterstützte Formate

| Dateiendung | `source_channel` | Was gelesen wird |
|---|---|---|
| `.eml` | `email` | Absender, Betreff, Datum, Text der Nachricht, Anhänge |
| `.txt` | `txt` | gesamter Text |
| `.pdf` | `pdf` | Text aller Seiten |
| `.xlsx` | `excel` | Zellinhalte des ersten Tabellenblatts |

- Das Format wird an der Dateiendung erkannt und am Dateiinhalt bestätigt. Passen beide nicht zusammen, gilt die Datei als beschädigt.
- Dateien bis 10 MB werden verarbeitet.
- Textdateien werden in UTF-8 und im Windows-Zeichensatz (Windows-1252) gelesen. Das Ergebnis ist immer UTF-8.
- Gescannte PDFs ohne Textebene werden nicht gelesen, OCR ist nicht vorgesehen (FA-06).

## 3. Das Ergebnis je Dokument

Für jedes Dokument entsteht genau ein Ergebnis, auch wenn der Import fehlschlägt.

| Feld | Typ | Inhalt | Bei welchem Format |
|---|---|---|---|
| `source_file` | Text | Pfad der Datei, relativ zum Projektordner | alle |
| `source_channel` | Text | `email`, `txt`, `pdf` oder `excel` | alle |
| `import_status` | Text | `imported` oder `import_failed` | alle |
| `error` | Objekt oder `null` | Fehler nach Abschnitt 5 | alle |
| `received_at` | Datum/Zeit | Eingangszeit (Abschnitt 4) | alle |
| `content_hash` | Text | SHA-256 der Datei, für die Duplikaterkennung (FA-24) | alle |
| `sender` | Text oder `null` | Absenderadresse | nur E-Mail |
| `subject` | Text oder `null` | Betreff | nur E-Mail |
| `text` | Text oder `null` | lesbarer Inhalt als Text | alle |
| `tables` | Liste | Tabellen als Zeilen und Zellen | nur Excel, sonst leer |
| `attachments` | Liste | gelesene Anhänge | nur E-Mail, sonst leer |

Fehlende Werte sind `null`, nie leere Texte und nie geschätzte Werte (wie in `interfaces.md`, Abschnitt 2).

**`text`** ist für alle Formate gefüllt, damit die KI-Extraktion jedes Dokument gleich behandeln kann (FA-04):

| Format | Inhalt von `text` |
|---|---|
| E-Mail | Text der Nachricht einschließlich zitierter Antworten; bei reinen HTML-Mails der Text ohne HTML-Auszeichnung |
| TXT | Inhalt der Datei |
| PDF | Text aller Seiten in ihrer Reihenfolge, Seiten getrennt durch einen Seitenvorschub (`\f`) |
| Excel | Zellinhalte zeilenweise, Zellen durch Tabulator getrennt |

**`tables`** enthält bei Excel die Zeilen des ersten Tabellenblatts. Leere Zeilen und Spalten am Rand fallen weg, leere Zellen innerhalb der Tabelle sind `null`. Datumswerte stehen im ISO-Format (`2027-01-25`), Zahlen bleiben Zahlen.

**`attachments`** enthält für jeden Anhang einer E-Mail, dessen Format unterstützt wird: `filename`, `source_channel`, `text`, `tables` und `error`. Eine E-Mail mit Anhang bleibt **ein** Dokument und damit eine Bestellung (Testfall A7). Anhänge in nicht unterstützten Formaten werden mit Fehler aufgeführt, aber nicht gelesen.

## 4. Eingangszeit

| Reihenfolge | Quelle für `received_at` |
|---|---|
| 1 | Eingangszeit, die beim Aufruf mitgegeben wird, z. B. von n8n, das die Ankunft der Datei kennt |
| 2 | E-Mail: Kopfzeile `Date`; PDF und Excel: Erstellungszeit in den Dokumenteigenschaften |
| 3 | Änderungszeit der Datei (z. B. bei TXT oder wenn die Datei beschädigt ist) |

Ein Datum im Text des Dokuments (z. B. „Datum: 15.12.2026“) wird nicht ausgewertet, denn das wäre bereits Interpretation. Datumsprüfungen in Phase 7 beziehen sich auf `received_at` (siehe `test-plan.md`, Abschnitt 3).

Git speichert keine Änderungszeiten von Dateien. Damit die Testdaten an jedem Tag und auf jedem Rechner dieselben Ergebnisse liefern, trägt jede PDF- und Excel-Testdatei ihre Eingangszeit in den Dokumenteigenschaften (`src/generate_orders.py`), so wie eine E-Mail in der Kopfzeile `Date`. Ausnahme ist die beschädigte Datei X-19; sie wird ohnehin als nicht lesbar gemeldet.

## 5. Fehler

Kann ein Dokument nicht gelesen werden, ist `import_status` gleich `import_failed`, `text` ist `null`, und `error` beschreibt den Grund im Fehlerformat aus `interfaces.md`, Abschnitt 2 (FA-05). Der Import bricht dabei nicht ab, die übrigen Dokumente werden weiter verarbeitet.

| `error.code` | Bedeutung | Beispiel aus den Testdaten |
|---|---|---|
| `UNSUPPORTED_FORMAT` | Dateiendung wird nicht unterstützt | – |
| `FILE_TOO_LARGE` | Datei größer als 10 MB | – |
| `FILE_CORRUPTED` | Datei beschädigt, verschlüsselt oder Endung passt nicht zum Inhalt | X-19.xlsx |
| `NO_TEXT` | PDF ohne Textebene, z. B. ein Scan | P-20.pdf |
| `EMPTY_DOCUMENT` | Datei lesbar, aber ohne Inhalt, z. B. leeres erstes Tabellenblatt | X-20.xlsx |

In der späteren Prüfung führen alle Importfehler zum Prüfergebnis `unreadable_file` (siehe `expected_results.json`).

```json
{
  "error": {
    "code": "NO_TEXT",
    "message": "Die PDF-Datei enthält keinen lesbaren Text.",
    "details": { "filename": "P-20.pdf" }
  }
}
```

## 6. Beispiel: E-Mail mit PDF-Anhang (E-05)

```json
{
  "source_file": "data/inbox/E-05.eml",
  "source_channel": "email",
  "import_status": "imported",
  "error": null,
  "received_at": "2026-12-09T07:52:00+01:00",
  "content_hash": "434765f9db5570507e9040a647eddc0800fc2043dee5e284d70f072681534853",
  "sender": "bestellungen@brunner-handel.example",
  "subject": "Bestellung BR-2026-384 (siehe Anhang)",
  "text": "Guten Tag,\n\nanbei erhalten Sie unsere Bestellung als PDF.\n\nMit freundlichen Grüßen\nClaudia Frei\n…",
  "tables": [],
  "attachments": [
    {
      "filename": "Bestellung_BR-2026-384.pdf",
      "source_channel": "pdf",
      "text": "Brunner Handel AG\nBahnhofstrasse 20, 5000 Aarau\nBestellung\n…\nTeeservice Retrospot, Keramik, 11-teilig\n4\nSets\n5,70 €\n…",
      "tables": [],
      "error": null
    }
  ]
}
```

## 7. Beispiel: Excel-Bestellung (X-01, gekürzt)

```json
{
  "source_file": "data/inbox/X-01.xlsx",
  "source_channel": "excel",
  "import_status": "imported",
  "error": null,
  "received_at": "2026-12-07T…",
  "content_hash": "…",
  "sender": null,
  "subject": null,
  "text": "Bestellung\nKunde\tBrenner Handel GmbH\nBestell-Nr.\tBR-2026-833\n…",
  "tables": [
    ["Bestellung", null, null, null],
    ["Kunde", "Brenner Handel GmbH", null, null],
    ["Liefertermin", "2027-01-25", null, null],
    ["Bezeichnung", "Menge", "Einheit", "Preis"],
    ["Buchstabenblock LOVE", 10, "Stück", 6.86]
  ],
  "attachments": []
}
```

## 8. Aufruf

Die zentrale Importfunktion (Aufgabe 5.4) steht in `src/data_import.py`. Im Terminal zeigt `python src/data_import.py data/inbox` eine Übersicht aller Dateien; mit `--out datei.json` werden die Ergebnisse zusätzlich gespeichert.

| Funktion | Eingabe | Ausgabe |
|---|---|---|
| `import_document` | Pfad einer Datei, optional die Eingangszeit | ein Ergebnis nach Abschnitt 3 |
| `import_folder` | Pfad eines Ordners, z. B. `data/inbox` | Liste der Ergebnisse aller Dateien, nach Dateiname sortiert |

## 9. Speicherung

Das Ergebnis wird beim Anlegen der Bestellung in die Tabelle `orders` übernommen. Jeder Wert wird nur an einer Stelle gespeichert.

| Feld | Spalte in `orders` |
|---|---|
| `source_file` | `source_ref` |
| `source_channel` | `source_channel` |
| `import_status` | `status` |
| `received_at` | `received_at` |
| `content_hash` | `content_hash` |
| `sender` | `sender` |
| `subject` | `subject` |
| `text`, `tables`, `attachments` | `raw_input` (JSON) |
| `error` | Prüfprotokoll mit dem Ergebnis `unreadable_file` |

## 10. Testdaten für den Import

| Dateien | Was damit geprüft wird |
|---|---|
| `data/inbox/E-01.eml` bis `E-20.eml` | E-Mail-Import, Absender, Betreff, Eingangszeit |
| `data/inbox/E-05.eml` | Anhang wird mitgelesen (A7) |
| `data/inbox/E-14.eml` | gleicher `content_hash` wie E-01 (Duplikat, B17) |
| `data/inbox/P-01.pdf` bis `P-20.pdf` | PDF-Import, `P-08.pdf` mit zwei Seiten |
| `data/inbox/X-01.xlsx` bis `X-20.xlsx` | Excel-Import |
| `P-20.pdf`, `X-19.xlsx`, `X-20.xlsx` | Fehlerfälle C1, C2, C3 |
| `tests/fixtures/T-01.txt` | TXT-Import in UTF-8 |
| `tests/fixtures/T-02.txt` | TXT-Import im Windows-Zeichensatz, Umlaute müssen richtig ankommen |
