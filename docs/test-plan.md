# Testkonzept

## 1. Zweck und Umfang

Das Testkonzept legt fest, wie geprüft wird, ob der Prototyp die funktionalen Anforderungen erfüllt: welche Teststufen es gibt, mit welchen Testdaten getestet wird und welche Anforderung durch welchen Test abgedeckt ist.

| Grundlage | Dokument |
|---|---|
| Anforderungen | Liste der funktionalen Anforderungen (Workstreams A bis I) |
| User Stories | User Stories zu allen Must-Anforderungen |
| Komponenten | `docs/architecture.md` |
| Testfälle | `docs/test-cases.md` |
| Soll-Ergebnisse | `data/ground_truth/expected_results.json` |

## 2. Teststufen

| Teststufe | Was wird geprüft | Vorgehen | Werkzeug |
|---|---|---|---|
| Modultest | einzelne Funktionen, z. B. Import, Bereinigung, Prüfregeln | automatisiert, mit kleinen Beispieldaten und den Testdokumenten | Pytest |
| Testdokumente (Ende-zu-Ende) | Import, Extraktion, Abgleich und Prüfung einer Bestellung | die 60 Bestelldokumente verarbeiten und mit den Soll-Ergebnissen vergleichen | Python, Pandas |
| Oberflächentest | Arbeitsliste, Prüfansicht, Korrektur, Dashboard | manuelle Testabläufe in der Oberfläche | Streamlit |
| Systemtest | Gesamtablauf mit Automatisierung, ERP-Übergabe und Kennzahlen | Bestellungen in den Eingangsordner legen und den Ablauf bis zur ERP-Auftragsnummer verfolgen | n8n, ERP-Simulation, MySQL |

## 3. Testdaten

| Testdaten | Ort |
|---|---|
| Stammdaten (100 Artikel, 50 Kunden, Niederlassungen, Postleitzahlen) | `data/master_data/` |
| Historische Bestellungen (500) | `data/historical/orders.csv` |
| Bestelldokumente (20 E-Mail, 20 PDF, 20 Excel) | `data/inbox/` |
| Soll-Ergebnisse je Dokument | `data/ground_truth/expected_results.json` |
| TXT-Bestellungen für den Import (UTF-8 und Windows-Zeichensatz) | `tests/fixtures/` |

Datumsprüfungen beziehen sich auf das **Eingangsdatum** der Bestellung (`received_at`), nicht auf das Datum des Testlaufs. So bleiben die Ergebnisse reproduzierbar.

## 4. Abnahmekriterien

Die Kennzahlen und Zielwerte werden vor der Evaluation festgelegt, z. B. Anteil richtig erkannter Felder, Anteil richtig zugeordneter Artikel, Automatisierungsquote sowie übersehene und fälschlich gemeldete Fehler.

## 5. Rückverfolgbarkeit

### 5.1 Lesehilfe

| Spalte | Bedeutung |
|---|---|
| User Story | ✓ = es gibt eine User Story; User Stories wurden nur für Must-Anforderungen geschrieben |
| Komponente | Teil der Architektur, der die Anforderung umsetzt |
| Testfälle | Fälle aus `test-cases.md`; „alle …“ bedeutet, dass die Anforderung von jedem dieser Dokumente mitgeprüft wird |
| Prüfung durch | Teststufe aus Abschnitt 2; **offen** = noch kein Test vorgesehen |

### 5.2 Matrix

#### A - Import der Bestellungen

| ID | Anforderung | Priorität | User Story | Komponente | Testfälle | Prüfung durch |
|---|---|---|---|---|---|---|
| FA-01 | E-Mail-Import | Must | ✓ | Eingangskanäle, Modul 1 Import | alle 20 E-Mails, A7 | Testdokumente |
| FA-02 | PDF-Import | Must | ✓ | Eingangskanäle, Modul 1 Import | alle 20 PDFs | Testdokumente |
| FA-03 | Excel-Import | Must | ✓ | Eingangskanäle, Modul 1 Import | alle 20 Excel-Dateien, C3 | Testdokumente |
| FA-03A | TXT-Import | Must | ✓ | Eingangskanäle, Modul 1 Import | T-01, T-02 (`tests/fixtures/`) | Modultest |
| FA-04 | Einheitliche Weiterverarbeitung | Must | ✓ | Modul 1 Import | alle 60 Dokumente, A7 | Testdokumente |
| FA-05 | Fehler beim Import | Must | ✓ | Modul 1 Import | C1, C2, C3 | Testdokumente |
| FA-06 | OCR für gescannte PDFs | Won't do | – | – | C1 (Bild-PDF wird als nicht lesbar gemeldet) | Testdokumente |

#### B - KI-gestützte Extraktion (LLM)

| ID | Anforderung | Priorität | User Story | Komponente | Testfälle | Prüfung durch |
|---|---|---|---|---|---|---|
| FA-07 | Datenextraktion | Must | ✓ | Modul 2 KI-Extraktion (Qwen) | alle lesbaren Dokumente, A1 | Testdokumente |
| FA-08 | Strukturierte Ausgabe | Must | ✓ | Modul 2 KI-Extraktion (Qwen) | alle lesbaren Dokumente | Testdokumente |
| FA-09 | Keine erfundenen Daten | Must | ✓ | Modul 2 KI-Extraktion (Qwen) | B1, B3, R1 | Testdokumente |
| TA-01 | Quellenangabe je Wert | – | – | Modul 2 KI-Extraktion (Qwen) | alle lesbaren Dokumente | Testdokumente |

#### C - Datenbereinigung und Standardisierung

| ID | Anforderung | Priorität | User Story | Komponente | Testfälle | Prüfung durch |
|---|---|---|---|---|---|---|
| FA-10 | Datumsformat | Must | ✓ | Modul 3 Bereinigung | A2 | Testdokumente |
| FA-11 | Mengen und Einheiten | Must | ✓ | Modul 3 Bereinigung | A3, A9, B19, B21 | Testdokumente |
| FA-12 | Produktbezeichnungen | Must | ✓ | Modul 3 Bereinigung | alle Positionen mit Farbe oder Format (49 Dokumente, z. B. E-01, E-13, P-08, X-05) | Testdokumente |
| FA-13 | Tippfehlertoleranz | Should | – | Modul 3 Bereinigung | A4 | Testdokumente |
| FA-14 | Orts- und Adressangaben | Should | – | Modul 3 Bereinigung | A5 | Testdokumente |

#### D - Abgleich mit Stammdaten

| ID | Anforderung | Priorität | User Story | Komponente | Testfälle | Prüfung durch |
|---|---|---|---|---|---|---|
| FA-15 | Kundenabgleich | Must | ✓ | Modul 4 Stammdatenabgleich | A1, B10, B23 | Testdokumente |
| FA-16 | Bestätigung des Firmennamens | Must | ✓ | Modul 4 Stammdatenabgleich | B10 | Testdokumente |
| FA-17 | Lieferort prüfen | Should | – | Modul 4 Stammdatenabgleich | A5, B12, B13 | Testdokumente |
| FA-18 | Artikelabgleich | Must | ✓ | Modul 4 Stammdatenabgleich | A4, A8, B14 | Testdokumente |
| FA-19 | Mehrdeutige Treffer | Must | ✓ | Modul 4 Stammdatenabgleich | B15 | Testdokumente |
| FA-20 | Preisübernahme | Must | ✓ | Modul 4 Stammdatenabgleich | A6 | Testdokumente |

#### E - Validierung und Fehlererkennung

| ID | Anforderung | Priorität | User Story | Komponente | Testfälle | Prüfung durch |
|---|---|---|---|---|---|---|
| FA-21 | Pflichtfeldprüfung | Must | ✓ | Modul 5 Qualitätsprüfung | B1, B2 | Testdokumente |
| FA-22 | Mengenplausibilitätsprüfung | Must | ✓ | Modul 5 Qualitätsprüfung | B4, B5, B21 | Testdokumente |
| FA-23 | Datumsplausibilität mit Klärung | Must | ✓ | Modul 5 Qualitätsprüfung | B6, B7, B8, B9 | Testdokumente |
| FA-24 | Duplikatserkennung | Must | ✓ | Modul 5 Qualitätsprüfung | B17 | Testdokumente |
| FA-25 | Ergänzungen/ Änderungen | Must | ✓ | Modul 5 Qualitätsprüfung | B18, B22 | Testdokumente |
| FA-26 | Widersprüche erkennen | Must | ✓ | Modul 5 Qualitätsprüfung | B11, B13, B16, B20, B23, B24 | Testdokumente |
| FA-27 | Prüfprotokoll | Must | ✓ | Modul 5 Qualitätsprüfung | alle Dokumente mit Fehlern | Testdokumente |
| FA-28 | Statusvergabe | Must | ✓ | Modul 5 Qualitätsprüfung | alle 60 Dokumente, D1 | Testdokumente |

#### F - Manuelle Prüfung (Ausnahmefälle)

| ID | Anforderung | Priorität | User Story | Komponente | Testfälle | Prüfung durch |
|---|---|---|---|---|---|---|
| FA-29 | Arbeitsliste | Must | ✓ | Streamlit | – | Oberflächentest |
| FA-30 | Prüfansicht | Must | ✓ | Streamlit | – | Oberflächentest |
| FA-31 | Korrigieren und Entscheiden | Must | ✓ | Streamlit | – | Oberflächentest |
| FA-32 | Änderungshistorie | Should | – | Streamlit | – | Oberflächentest |

#### G - Übergabe an das ERP-System

| ID | Anforderung | Priorität | User Story | Komponente | Testfälle | Prüfung durch |
|---|---|---|---|---|---|---|
| FA-33 | Simuliertes ERP | Must | ✓ | ERP-Simulation | – | Systemtest |
| FA-34 | Übertragung | Must | ✓ | Modul 6 ERP-Übergabe | – | Systemtest |
| FA-35 | Rückmeldung verarbeiten | Must | ✓ | Modul 6 ERP-Übergabe | – | Systemtest |
| FA-36 | Keine Doppelbuchungen | Should | – | Modul 6 ERP-Übergabe | – | Systemtest |
| FA-37 | Wiederholung bei Fehlern | Could | – | n8n, Modul 6 ERP-Übergabe | – | Systemtest |

#### H - Kennzahlen und Visualisierung

| ID | Anforderung | Priorität | User Story | Komponente | Testfälle | Prüfung durch |
|---|---|---|---|---|---|---|
| FA-38 | Prozesskennzahlen | Must | ✓ | Modul 7 Kennzahlen | – | Systemtest |
| FA-39 | Qualitätskennzahlen | Must | ✓ | Modul 7 Kennzahlen | – | Systemtest |
| FA-40 | Dashboard | Must | ✓ | Streamlit | – | Oberflächentest |
| FA-41 | Bestellübersicht | Should | – | Streamlit | – | Oberflächentest |

#### I - Automatisierung

| ID | Anforderung | Priorität | User Story | Komponente | Testfälle | Prüfung durch |
|---|---|---|---|---|---|---|
| FA-42 | Automatischer Prozessablauf | Must | ✓ | n8n | – | Systemtest |

### 5.3 Abdeckung

| | Anzahl |
|---|---|
| Anforderungen gesamt (einschließlich TA-01) | 44 |
| davon Must | 35 |
| Must mit User Story | 35 |
| Must mit Testdokumenten | 24 |
| Must mit Modul-, Oberflächen- oder Systemtest | 11 |
| Must ohne Test | 0 |

## 6. Lücken und offene Punkte

| Nr. | Punkt | Vorschlag |
|---|---|---|
| 1 | **FA-12 (Produktbezeichnungen) wird über die Artikelnummer geprüft.** Die Soll-Ergebnisse enthalten je Position die erwartete Artikelnummer. Farbe und Format dieses Artikels stehen in `products.csv`. | Keine eigenen Soll-Werte für Farbe und Format, sonst wären sie doppelt gespeichert. Der Test vergleicht die erkannten Merkmale mit den Stammdaten des erwarteten Artikels. **OP gelöst**|
