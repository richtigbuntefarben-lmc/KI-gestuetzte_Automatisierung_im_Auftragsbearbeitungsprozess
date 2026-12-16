# Datensatzbeschreibung – UCI Online Retail II

Ausgangsdatensatz analysieren zur Erstellung und Aufbereitung der Testdaten

Anmerkung: Der Datensatz stammt von einem britischen Großhändler für Geschenk- und Wohnaccessoires, dessen Kunden überwiegend Einzelhändler sind. Das Handelsunternehmen im Projekt wird deshalb als Großhändler dieser Branche betrachtet. 

---

## 1. Zweck

Der Datensatz bildet die Grundlage für die Testdaten des Prototyps:

- **Produktstammdaten** (100 Artikel) → `data/master_data/products.csv`
- **Kundenstammdaten** (50 Kunden) → `data/master_data/customers.csv`
- **Lieferadressen** (1 bis 3 je Kunde) → `data/master_data/customer_branches.csv`
- **Postleitzahlen und Orte** → `data/master_data/postal_areas.csv`
- **Historische Bestellungen** (500 Bestellungen) → `data/historical/orders.csv`
- Ausgangsmaterial für die **synthetischen Bestelldokumente** (E-Mail, PDF, Excel)

Dieses Dokument beschreibt Herkunft, Aufbau und Datenqualität des Datensatzes und bewertet, wie gut er zum Projekt passt.

---

## 2. Herkunft und Metadaten aus UCI

| Merkmal | Angabe |
|---|---|
| Name | Online Retail II |
| Quelle | UCI Machine Learning Repository, Datensatz-ID 502 |
| Link | https://archive.ics.uci.edu/dataset/502/online+retail+ii |
| Ersteller | Daqing Chen (London South Bank University) |
| DOI | 10.24432/C5CG6D |
| Lizenz | Creative Commons Attribution 4.0 International (CC BY 4.0) |
| Datei | `online_retail_II.xlsx`, 43,5 MB |
| Umfang laut UCI | 1.067.371 Datensätze |
| Zeitraum | 01.12.2009 bis 09.12.2011 |
| Unternehmen | Britischer, registrierter Online-Händler ohne Ladengeschäft |
| Sortiment | Überwiegend Geschenkartikel für alle Anlässe |
| Kundschaft | Viele Kunden sind Großhändler |
| Fehlende Werte | Ja, laut UCI vorhanden |

**Zitierweise:** Chen, D. (2012). *Online Retail II* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5CG6D

**Ablage im Projekt:** Die Originaldatei wird **nicht** ins Repository übernommen (Größe). Sie liegt lokal in `data/raw/`, dieser Ordner steht in der `.gitignore`. Jedes Teammitglied lädt die Datei selbst über den Link oben herunter.

---

## 3. Aufbau

Jede Zeile ist **eine Position einer Rechnung**, also ein Artikel mit Menge und Preis. Eine Rechnung mit fünf Artikeln steht in fünf Zeilen mit derselben Rechnungsnummer.

| Spalte in der Datei | Bedeutung laut UCI | Typ | Beispiel |
|---|---|---|---|
| `Invoice` | Rechnungsnummer, 6-stellig. Beginnt sie mit „C“, handelt es sich um ein Storno. | Text | `489434` |
| `StockCode` | Artikelnummer, 5-stellig, eindeutig je Artikel | Text | `85048` |
| `Description` | Artikelbezeichnung | Text | `PINK CHERRY LIGHTS` |
| `Quantity` | Menge je Artikel und Rechnung | Ganzzahl | `12` |
| `InvoiceDate` | Datum und Uhrzeit der Rechnung | Datum/Zeit | `01.12.2009 07:45` |
| `Price` | Preis je Einheit in **britischen Pfund (GBP)** | Dezimalzahl | `6.75` |
| `Customer ID` | Kundennummer, 5-stellig | Zahl | `13085` |
| `Country` | Land, in dem der Kunde ansässig ist | Text | `United Kingdom` |

**Hinweise zum Aufbau:**
- Die Spaltennamen in der Datei weichen von der UCI-Beschreibung ab (dort z. B. `InvoiceNo`, `UnitPrice`, `CustomerID`).
- Artikelnummern sind nicht immer rein 5-stellig. Bei 12,6 % der Positionen folgt ein Buchstabenzusatz, meist für Varianten, z. B. `79323P` (pink) und `79323W` (weiß).
- Artikelbezeichnungen sind **englisch** und fast durchgehend in **Großbuchstaben** geschrieben.
- `Customer ID` wird beim Einlesen mit Pandas als Dezimalzahl gelesen (z. B. `13085.0`), weil die Spalte leere Werte enthält. Für die Stammdaten wird sie in Text ohne Nachkommastelle umgewandelt (`13085`).
- Die Datei enthält **zwei Tabellenblätter**: `Year 2009-2010` (525.461 Zeilen) und `Year 2010-2011` (541.910 Zeilen). Für die Auswertung werden beide eingelesen und zusammengeführt.

---

## 4. Kennzahlen und Datenqualität

Die Werte wurden mit Python (Pandas) direkt aus der Originaldatei ermittelt (Stand: 14.12.2026).

### 4.1 Umfang

| Kennzahl | Wert |
|---|---|
| Zeilen (Bestellpositionen) | 1.067.371 |
| Rechnungen | 53.628 |
| Artikelcodes | 5.304 |
| Kunden mit Kundennummer | 5.942 |
| Länder | 43 |
| Zeitraum | 01.12.2009 – 09.12.2011 |

### 4.2 Datenqualität

| Prüfung | Zeilen | Anteil |
|---|---|---|
| Fehlende Kundennummer (`Customer ID`) | 243.007 | 22,8 % |
| Fehlende Artikelbezeichnung | 4.382 | 0,4 % |
| Stornos (Rechnungsnummer beginnt mit „C“) | 19.494 | 1,8 % |
| Menge ≤ 0 | 22.950 | 2,2 % |
| Preis = 0 | 6.202 | 0,6 % |
| Preis < 0 | 5 | 0,0 % |
| Exakte Duplikate (ganze Zeile) | 34.335 | 3,2 % |
| Artikelcodes ohne Produktbezug | 6.093 | 0,6 % |
| Verkaufspositionen (kein Storno, Produktcode, Menge > 0, Preis > 0) | 1.036.877 | 97,1 % |

### 4.3 Weitere Auffälligkeiten

| Merkmal | Wert |
|---|---|
| Artikelcodes mit mehreren Bezeichnungen | 1.232 |
| Bezeichnungen mit Leerzeichen am Anfang oder Ende | 213.039 Zeilen |
| Rechnungen mit Präfix „A“ (Buchungskorrekturen) | 6 |
| Anteil Zeilen aus United Kingdom | 91,9 % |
| Menge je Verkaufsposition (Median / 99 %-Quantil / Maximum) | 3 / 100 / 80.995 |
| Preis je Einheit in GBP (Median / Maximum) | 2,10 / 1.157,15 |
| Positionen je Rechnung (Median / Maximum) | 16 / 1.348 |

### 4.4 Erkenntnisse

- **Fast ein Viertel der Positionen hat keine Kundennummer.** Für Kundenstammdaten und historische Bestellungen kommen nur Zeilen mit `Customer ID` in Frage. Mit 5.942 Kunden bleibt die Auswahl von 50 Kunden trotzdem problemlos möglich.
- **Artikelcodes ohne Produktbezug** müssen herausgefiltert werden. Die häufigsten sind:

  | Code | Bezeichnung im Datensatz | Bedeutung |
  |---|---|---|
  | `POST` | POSTAGE | Porto |
  | `DOT` | DOTCOM POSTAGE | Porto Online-Shop |
  | `M` | Manual | manuelle Buchung |
  | `C2` | CARRIAGE | Fracht |
  | `D` | Discount | Rabatt |
  | `S` | SAMPLES | Muster |
  | `BANK CHARGES` | Bank Charges | Bankgebühren |
  | `ADJUST` | Adjustment by … | Korrekturbuchung |
  | `AMAZONFEE` | AMAZON FEE | Marktplatzgebühr |
  | `gift_0001_…` | Dotcomgiftshop Gift Voucher | Gutscheine |

- **Negative Preise** gibt es nur bei fünf Buchungen „Adjust bad debt“ (Forderungsausfälle) mit dem Code `B` und Rechnungsnummern mit Präfix „A“.
- **Uneinheitliche Bezeichnungen:** 1.232 Artikelcodes haben mehrere Bezeichnungen. Beispiel `79323W`: „WHITE CHERRY LIGHTS“ (227×), „ WHITE CHERRY LIGHTS“ mit Leerzeichen am Anfang (249×) und „Unsaleable, destroyed.“ (1×, Lagerbuchung unter Artikelcode). Für die Stammdaten wird je Artikel die häufigste bereinigte Bezeichnung verwendet.
- **Leerzeichen:** 213.039 Bezeichnungen haben Leerzeichen am Anfang oder Ende, fast alle am Ende. Diese werden beim Einlesen entfernt.
- **Großhandelsmengen und Ausreißer:** Der Median der Menge je Position liegt bei 3, 99 % aller Positionen liegen bei höchstens 100 Stück. Einzelne Positionen sind extrem hoch: Das Maximum von 80.995 Stück („PAPER CRAFT, LITTLE BIRDIE“, Rechnung 581483) ist ein deutlicher Ausreißer. Für die Plausibilitätsprüfung (FA-22) eignen sich deshalb Grenzen je Artikel auf Basis der historischen Bestellungen besser als eine feste Obergrenze.
- **Starker UK-Schwerpunkt:** 91,9 % der Zeilen stammen von Kunden aus Großbritannien. Bei der Auswahl der 50 Kunden sollten bewusst auch andere Länder vertreten sein.

### 4.5 Bedeutung der Prüfungen

| Prüfung | Bedeutung für das Projekt |
|---|---|
| Fehlende Customer ID | Positionen ohne Kunde sind für Kundenstammdaten und historische Bestellungen unbrauchbar. |
| Fehlende Description | Artikel ohne Bezeichnung können nicht abgeglichen werden. |
| Stornos (Rechnungsnummer mit „C“) | Gehören nicht zu den historischen Bestellungen. |
| Menge ≤ 0 | Rücksendungen, Korrekturen oder Fehler |
| Preis = 0 oder < 0 | Gratisartikel, Korrekturen oder Buchungen wie Forderungsausfälle |
| Exakte Duplikate | Doppelt erfasste Zeilen |
| Artikelcodes ohne Produktbezug | Codes wie Porto, Gebühren oder manuelle Buchungen, keine Artikel |
| Artikelcodes mit mehreren Beschreibungen | Uneinheitliche Bezeichnungen für denselben Artikel |
| Mengenverteilung | Grundlage für Plausibilitätsgrenzen (FA-22), da viele Kunden Großhändler sind |

---

## 5. Eignung für das Projekt

### 5.1 Was der Datensatz liefert

| Bedarf im Projekt | Aus dem Datensatz | Tabelle im Datenmodell |
|---|---|---|
| Artikelnummer | `StockCode` | `article.article_number` |
| Artikelbezeichnung | `Description` | `article.name` |
| Preis | `Price` | `article.unit_price` |
| Kundennummer | `Customer ID` | `customer.customer_id` |
| Land | `Country` | `customer.country` |
| Historische Bestellungen | Rechnungen mit Positionen | historische Bestellungen (Phase 4.3) |
| Realistische Mengen und Bestellmuster | `Quantity`, Positionen je Rechnung | Testbestellungen, Plausibilitätsgrenzen |

### 5.2 Was fehlt und ergänzt werden muss

| Fehlt im Datensatz | Lösung |
|---|---|
| Firmennamen, E-Mail-Domains | synthetisch erzeugen, mit reservierter Endung `.example` (z. B. `zipf-gmbh.example`) |
| Niederlassungen, Lieferadressen | synthetisch erzeugt (`customer_branch`, Postleitzahl und Ort in `postal_area`): 1 bis 3 Standorte je Kunde in Hauptstädten der Bundesländer, Kantone, Provinzen bzw. Regionen des Kundenlandes. Stadt, Straße und Postleitzahl sind echt, die Hausnummern erfunden. Britische und niederländische Postleitzahlen sind vollständig (in den Niederlanden passend zum Hausnummernbereich), für Irland nur der Eircode-Routing-Key, da ein vollständiger Eircode genau ein Gebäude bezeichnet. In Großbritannien zusätzlich große Städte. |
| Einheiten (Stück, Packung …) | aus der Bezeichnung ableiten oder einheitlich „Stück“ |
| Kategorie, Farbe, Format | optional aus der Bezeichnung ableiten (z. B. „PINK“, „SMALL“) |
| Deutsche Artikelbezeichnungen | in den Testbestellungen verwendet (`src/generate_orders.py`); ob sie zusätzlich als Alias (`article_alias`) gespeichert werden, wird beim Bau des Prototyps entschieden |
| Lieferdatum, Lieferort je Bestellung | synthetisch für die Bestelldokumente erzeugen |

### 5.3 Besonderheiten, die das Projekt beeinflussen

| Besonderheit | Auswirkung | Empfehlung |
|---|---|---|
| **Englische Artikelbezeichnungen**, Bestellungen auf Deutsch | Abgleich über reine Schreibweise (RapidFuzz) reicht nicht | mehrsprachiges Sentence-Transformers-Modell und deutsche Aliase |
| **Preise in GBP** | Projekt und ERP rechnen in Euro | Preise einmalig mit festem Kurs umrechnen und Kurs dokumentieren, oder Währung GBP beibehalten. Entscheidung im Team. |
| **Großhandelsmengen** | Hohe Mengen sind normal, nicht automatisch Fehler | Plausibilitätsgrenzen je Artikel aus den historischen Bestellungen ableiten |
| **Geschenkartikel statt Büromaterial** | Das Zipf-Beispiel der Projektdefinition (Kopierpapier, Toner, Ordner) passt nicht zum Sortiment | Testbestellungen mit Artikeln aus dem Datensatz bilden. Das Zipf-Beispiel bleibt nur Veranschaulichung. |
| **Varianten über Buchstabenzusatz** (`79323P`, `79323W`) | Ähnliche Artikel, die sich nur in der Farbe unterscheiden | Gute Testfälle für mehrdeutige Treffer (FA-19) |
| **Datenqualitätsprobleme** (Stornos, fehlende Werte, Nicht-Produktcodes) | Rohdaten nicht direkt verwendbar | Bereinigung in `src/prepare_data.py` (Phase 4.2 und 4.3) |

---

## 6. Vorschlag für die Auswahl (Phase 4.2 und 4.3)

| Datenbestand | Anzahl | Auswahlregel |
|---|---|---|
| Produkte | 100 | Nur echte Produktcodes, Bezeichnung vorhanden, Preis > 0. Häufig verkaufte Artikel bevorzugen, einige Farbvarianten bewusst aufnehmen. |
| Kunden | 50 | Nur mit Customer ID, mindestens mehrere Bestellungen im Zeitraum, mehrere Länder vertreten |
| Historische Bestellungen | 500 | Rechnungen der 50 Kunden, ohne Stornos, nur Positionen mit den 100 ausgewählten Produkten |

**Zeitraum der historischen Bestellungen:** Die Rechnungen stammen vom Dezember 2009 bis Dezember 2011. Damit die Daten aktueller wirken, werden sie in den Zeitraum Januar 2023 bis November 2026 verschoben. Monat, Tag und Uhrzeit bleiben dabei erhalten (das Weihnachtsgeschäft im Herbst bleibt sichtbar), das Datum wird um höchstens drei Tage verschoben, damit der Wochentag gleich bleibt. Lieferdatum (2 bis 10 Werktage nach Bestellung) und Lieferort (eine Niederlassung des Kunden) sind synthetisch. Die Spalte `source_invoice` enthält die ursprüngliche Rechnungsnummer, sodass jede Bestellung auf den Rohdatensatz zurückgeführt werden kann.

Die Auswahl erfolgt reproduzierbar im Skript `src/prepare_data.py` (fester Zufallswert).

---

## 7. Lizenz, Änderungen und Datenschutz

Der Datensatz steht unter **CC BY 4.0** (https://creativecommons.org/licenses/by/4.0/). Nutzung, Veränderung und Weitergabe sind für jeden Zweck erlaubt, wenn die Quelle genannt, die Lizenz angegeben und Änderungen kenntlich gemacht werden. Die Quellenangabe steht in Abschnitt 2 und in der README. Sie gilt auch für die Dateien in `data/master_data/` und `data/historical/`, weil diese aus dem Datensatz abgeleitet sind.

**Änderungen gegenüber dem Original:** Bereinigung (Stornos, Nicht-Produkt-Codes, fehlende Kunden, Dubletten entfernt), Auswahl von 100 Artikeln und 50 Kunden, Umrechnung der Preise in EUR, Ableitung von Kategorie, Farbe, Format und Einheit aus der Bezeichnung, Verschiebung der Bestelldaten in den Zeitraum 2023 bis 2026, Ergänzung synthetischer Firmennamen, E-Mail-Domains, Niederlassungen, Liefertermine und Bestelldokumente.

**Modelle:** Die verwendeten Modelle stehen unter Lizenzen, die die Nutzung im Projekt erlauben.

| Modell | Verwendung | Lizenz |
|---|---|---|
| Qwen2.5-7B-Instruct (über Ollama) | Extraktion der Bestelldaten | Apache 2.0 |
| paraphrase-multilingual-MiniLM-L12-v2 (Sentence Transformers) | Abgleich der Artikel nach Bedeutung | Apache 2.0 |

**Datenschutz und reale Bezüge:** Die Daten enthalten keine personenbezogenen Daten. Die Kundennummern aus UCI sind Zahlen ohne Bezug zu Personen; Firmennamen und Ansprechpartner sind erfunden. Alle E-Mail-Domains enden auf `.example`, eine für Beispiele reservierte Endung (RFC 2606). Adressen bestehen aus realen Straßen und Postleitzahlen mit erfundenen Hausnummern.
