# Schnittstellen – Intelligent Order Processing

**Projekt:** KI-gestützte Automatisierung eines betrieblichen Auftragsbearbeitungsprozesses
**Phase:** 3 – Systemarchitektur und Datenmodell
**Grundlage:** Soll-Prozess (BPMN) · Technologiefluss
**Zugehörige Dokumente:** [architecture.md](architecture.md) · [architecture.png](architecture.png) · [data-model.png](data-model.png)

Alle Beispielwerte (Kunden-IDs, Artikelnummern, Preise) sind **Testdaten** zur Veranschaulichung. Das Beispiel ist die Zipf-Bestellung aus der Projektdefinition. Bei Stammdaten aus UCI Online Retail II haben Artikelnummern das Format der UCI-`StockCode`s (z. B. `85123A`), siehe architecture.md, OP-02.

---

## 1. Übersicht

| Nr. | Schnittstelle | Von → Nach | Technik | BPMN | Anforderungen |
|---|---|---|---|---|---|
| S1 | Bestelleingang | Kunde → n8n | IMAP, Dateisystem | *Bestellung abgeben* → *Bestellung Eingang* | FA-01, FA-02, FA-03, FA-03A |
| S2 | Prozesssteuerung | n8n → Order Service | REST, JSON | Lane KI-Anwendung | FA-42 |
| S3 | KI-Extraktion | Order Service ↔ Qwen / Ollama | HTTP, JSON | *Bestelldaten extrahieren (LLM)* | FA-07, FA-08, FA-09, TA-01 |
| – | Stammdatenabgleich (intern) | Order Service ↔ Sentence Transformers | Python-Bibliothek | *Kunden- und Produktdaten abgleichen* | FA-15, FA-16, FA-17, FA-18, FA-19, FA-20 |
| S4 | ERP-Übergabe | Order Service ↔ ERP-Simulation | REST, JSON | *ERP Status prüfen*, *an ERP übertragen*, *ERP-Rückmeldung empfangen* | FA-33, FA-34, FA-35, FA-36, FA-37 |
| S5 | Benutzeroberfläche | Streamlit ↔ Order Service | REST, JSON | Lane Mitarbeiter | FA-29, FA-30, FA-31, FA-32, FA-40, FA-41 |
| S6 | Rückmeldung an den Workflow | Order Service → n8n | Webhook (HTTP) | *Bestellung zurück an die KI-Anwendung*, *erneut zur Übertragung freigeben* | FA-42 |

---

## 2. Allgemeine Konventionen

| Thema | Festlegung |
|---|---|
| Basis-URL Order Service | `http://localhost:8000/api/v1` |
| Basis-URL ERP-Simulation | `http://localhost:8001/erp/v1` |
| Basis-URL Ollama | `http://localhost:11434` |
| Datenformat | JSON, UTF-8 |
| Datum / Zeit | ISO 8601: `2026-12-15` bzw. `2026-12-14T09:30:00+01:00` |
| Beträge | Dezimalzahl, Punkt als Trennzeichen (`12.49`) |
| Fehlende Werte | `null` (nie leere Strings oder geschätzte Werte) |

**Einheitliches Fehlerformat** (Order Service und ERP-Simulation):

```json
{
  "error": {
    "code": "UNSUPPORTED_FORMAT",
    "message": "Dateityp .docx wird nicht unterstützt.",
    "details": { "filename": "bestellung.docx" }
  }
}
```

| HTTP-Code | Bedeutung |
|---|---|
| 200 / 201 | Erfolgreich / angelegt |
| 400 | Anfrage fehlerhaft |
| 404 | Nicht gefunden |
| 409 | Konflikt, z. B. Status lässt die Aktion nicht zu |
| 415 | Dateiformat nicht unterstützt |
| 422 | Daten ungültig (fachlicher Fehler) |
| 502 / 503 | Nachgelagertes System nicht erreichbar (technischer Fehler) |

---

## 3. S1 – Bestelleingang und Rohdaten

| Kanal | Quelle | Auslesen mit | Übernommene Inhalte |
|---|---|---|---|
| E-Mail | Postfach per IMAP (n8n-Trigger) | n8n | Absender, Betreff, Empfangszeit, Text, Anhänge |
| PDF | Anhang oder Eingangsordner `data/inbox/` | pypdf | Text aller Seiten |
| Excel | Anhang oder Eingangsordner `data/inbox/` | OpenPyXL | Zellinhalte des ersten Tabellenblatts |

**Eingabedaten validieren** (BPMN): Unterstützt werden `.pdf`, `.xlsx`, `.eml` bis 10 MB. Gescannte PDFs ohne Textebene sind nicht im Umfang (FA-06). Ist eine Datei nicht lesbar, leer oder nicht unterstützt, erhält die Bestellung den Status `import_failed` (FA-05).

**Rohdaten (JSON)**, wie sie Modul 1 erzeugt und in `orders.raw_input` speichert:

```json
{
  "source_channel": "email",
  "sender": "einkauf@zipf-gmbh.de",
  "subject": "Bestellung Büromaterial",
  "received_at": "2026-12-14T08:12:00+01:00",
  "text": "Guten tag\nWir benötigen 20 Packungen Kopierpaper A4, 5 Stück schwarze Toner HP 156B und 10 Ordner in Blau.\nBitte liefern Sie bi zum 15.12.2026 an unsere Niederlassung in Dortmund.\nDaniel Zipf",
  "tables": [],
  "attachments": []
}
```

Bei Excel-Dateien enthält `tables` die Zeilen des Tabellenblatts, z. B. `[["Artikel", "Menge", "Einheit"], ["Kopierpapier A4", 20, "Packung"]]`.

---

## 4. S2 – Order Service API (n8n → Order Service)

### 4.1 Bestellung importieren

`POST /orders/import`

**E-Mail** (`application/json`): Felder wie in den Rohdaten oben (`source_channel`, `sender`, `subject`, `received_at`, `body`).

**Datei** (`multipart/form-data`):

| Feld | Pflicht | Beschreibung |
|---|---|---|
| `file` | ja | PDF- oder Excel-Datei |
| `source_channel` | ja | `pdf` oder `excel` |
| `sender` | nein | Absender, falls aus einer E-Mail |
| `received_at` | nein | Eingangszeit |

**Antwort `201 Created`**

```json
{
  "order_id": 1042,
  "status": "imported",
  "duplicate_of": null
}
```

| Fall | Antwort |
|---|---|
| Eingabedaten ungültig | `415` bzw. `422`, Bestellung mit Status `import_failed` |
| Gleicher Inhalt bereits vorhanden | `201`, `duplicate_of` enthält die vorhandene Bestell-ID (FA-24) |

### 4.2 Bestellung verarbeiten

`POST /orders/{order_id}/process`

Führt Extraktion, Bereinigung, Stammdatenabgleich und Qualitätsprüfung aus (Module 2–5).

**Antwort `200 OK`**

```json
{
  "order_id": 1042,
  "status": "review_required",
  "customer": { "customer_id": "K-1042", "name": "Zipf GmbH", "confirmed": true },
  "delivery_date": "2026-12-15",
  "delivery_branch": { "branch_id": 3, "city": "Dortmund" },
  "checks": [
    { "check": "Kundendaten",        "result": "Kunde gefunden",          "measure": "Kunden-ID zuordnen",        "severity": "info" },
    { "check": "Datum",              "result": "gültig",                  "measure": "Standard anwenden",         "severity": "info" },
    { "check": "Neu/Ergänzung",      "result": "neue Bestellung",         "measure": "keine",                     "severity": "info" },
    { "check": "Toner",              "result": "Artikel gefunden",        "measure": "Artikel-ID zuordnen",       "severity": "info" },
    { "check": "Kopierpapier",       "result": "mehrere Artikel möglich", "measure": "Klärung",                   "severity": "warning" },
    { "check": "Ordner",             "result": "mehrere Artikel möglich", "measure": "Klärung",                   "severity": "warning" },
    { "check": "Mengenangaben",      "result": "gültig",                  "measure": "übernehmen",                "severity": "info" },
    { "check": "Preis",              "result": "nicht angegeben",         "measure": "aus Stammdaten übernehmen", "severity": "info" }
  ]
}
```

`status` ist danach `auto_approved` (*Bestellung fehlerfrei?* – Ja) oder `review_required` (*Bestellung zur Prüfung melden*).

### 4.3 Bestellung an das ERP übertragen

`POST /orders/{order_id}/transmit`

Nur bei Status `auto_approved`, `approved` oder `transmission_retry`. Ein Aufruf entspricht **einem Durchlauf** von *ERP Status prüfen* bis *Fehlerart bestimmen*:

1. ERP-Status prüfen: `GET /erp/v1/orders?source_order_id={order_id}`
2. Bereits vorhanden → Bestellung als übertragen markieren, keine neue Buchung
3. Sonst übertragen: `POST /erp/v1/orders`
4. Rückmeldung auswerten und bei Fehler die Fehlerart bestimmen

**Antwort `200 OK`** (je nach Ergebnis)

```json
{
  "order_id": 1042,
  "status": "transmitted",
  "already_in_erp": false,
  "erp_order_number": "ERP-2026-000123",
  "attempt_no": 1
}
```

```json
{
  "order_id": 1042,
  "status": "transmission_retry",
  "error_type": "technical",
  "attempt_no": 1,
  "max_attempts": 3,
  "retry_after_seconds": 60
}
```

```json
{
  "order_id": 1042,
  "status": "transmission_failed",
  "error_type": "business",
  "attempt_no": 1,
  "error_message": "Artikelnummer ART-3010 im ERP unbekannt"
}
```

| Ergebnis | BPMN | Nächster Schritt in n8n |
|---|---|---|
| `transmitted`, `already_in_erp: true` | *Bestellung im ERP vorhanden?* – Ja | Ende |
| `transmitted` | *Übertragung erfolgreich?* – Ja | Ende |
| `transmission_retry` | *Technischer Fehler?* – Ja, *Max. Versuche erreicht?* – Nein | `retry_after_seconds` warten, dann erneut `transmit` |
| `transmission_failed`, `error_type: technical` | *Max. Versuche erreicht?* – Ja → *Fehler protokollieren* | Mitarbeiter informieren |
| `transmission_failed`, `error_type: business` | *Technischer Fehler?* – Nein | Mitarbeiter informieren |

Der Order Service zählt die Versuche (`erp_transmission.attempt_no`) und entscheidet, ob ein weiterer Versuch erlaubt ist. n8n übernimmt nur das Warten.

### 4.4 Statusabfrage

`GET /orders/{order_id}` liefert Kopfdaten, Positionen, Prüfprotokoll, Kandidaten, Übertragungsversuche und aktuellen Status (auch von S5 genutzt).

### 4.5 n8n-Workflows

**Workflow A – Bestelleingang**
1. Trigger: neue E-Mail (IMAP) oder neue Datei im Eingangsordner
2. `POST /orders/import`
3. `import_failed` oder `duplicate_of` gesetzt → Mitarbeiter informieren, Ende
4. `POST /orders/{id}/process`
5. `review_required` → Mitarbeiter informieren, Ende
6. `auto_approved` → Workflow B starten

**Workflow B – ERP-Übertragung** (Start aus Workflow A oder per Webhook S6)
1. `POST /orders/{id}/transmit`
2. `transmitted` → Ende
3. `transmission_retry` → Wait-Knoten (`retry_after_seconds`), zurück zu Schritt 1
4. `transmission_failed` → Mitarbeiter informieren, Ende

Bei technischen Fehlern des Order Service selbst (`5xx` bei `import` oder `process`) wiederholt n8n den Aufruf bis zu dreimal.

---

## 5. S3 – KI-Extraktion (Order Service ↔ Qwen / Ollama)

### 5.1 Anfrage

`POST http://localhost:11434/api/chat`

```json
{
  "model": "qwen2.5:7b",
  "stream": false,
  "options": { "temperature": 0 },
  "format": { "$ref": "Schema aus Abschnitt 5.2" },
  "messages": [
    {
      "role": "system",
      "content": "Du extrahierst Bestelldaten. Gib ausschließlich JSON nach dem vorgegebenen Schema zurück. Übernimm nur Angaben, die im Text stehen. Erfinde nichts. Fehlt eine Angabe, setze value auf null. Gib zu jedem Wert die Textstelle und eine Konfidenz zwischen 0 und 1 an. Ordne keine Kunden-IDs, Artikelnummern oder Preise zu."
    },
    {
      "role": "user",
      "content": "Absender: einkauf@zipf-gmbh.de\nEmpfangen: 2026-12-14\nBetreff: Bestellung Büromaterial\n\nGuten tag\nWir benötigen 20 Packungen Kopierpaper A4, 5 Stück schwarze Toner HP 156B und 10 Ordner in Blau.\nBitte liefern Sie bi zum 15.12.2026 an unsere Niederlassung in Dortmund.\nDaniel Zipf"
    }
  ]
}
```

Im Feld `format` steht das vollständige JSON-Schema aus 5.2. Ollama erzwingt damit eine Antwort in genau dieser Struktur. Der Extraktionsprompt wird versioniert im Ordner `prompts/` gepflegt. Die Version wird in `extraction.prompt_version` gespeichert.

### 5.2 Ausgabeschema (vereinfacht)

```json
{
  "type": "object",
  "required": ["customer", "delivery_date", "delivery_location", "items"],
  "properties": {
    "customer":          { "$ref": "#/$defs/field" },
    "delivery_date":     { "$ref": "#/$defs/field" },
    "delivery_location": { "$ref": "#/$defs/field" },
    "items": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["product", "quantity", "unit"],
        "properties": {
          "product":  { "$ref": "#/$defs/field" },
          "quantity": { "$ref": "#/$defs/field" },
          "unit":     { "$ref": "#/$defs/field" }
        }
      }
    }
  },
  "$defs": {
    "field": {
      "type": "object",
      "required": ["value", "source_text", "confidence"],
      "properties": {
        "value":       { "type": ["string", "number", "null"] },
        "source_text": { "type": ["string", "null"] },
        "confidence":  { "type": "number", "minimum": 0, "maximum": 1 }
      }
    }
  }
}
```

### 5.3 Antwort (Inhalt von `message.content`)

```json
{
  "customer":          { "value": "Zipf GmbH",  "source_text": "einkauf@zipf-gmbh.de · Daniel Zipf", "confidence": 0.78 },
  "delivery_date":     { "value": "2026-12-15", "source_text": "bi zum 15.12.2026",                  "confidence": 0.97 },
  "delivery_location": { "value": "Dortmund",   "source_text": "Niederlassung in Dortmund",          "confidence": 0.95 },
  "items": [
    {
      "product":  { "value": "Kopierpapier A4", "source_text": "Kopierpaper A4", "confidence": 0.92 },
      "quantity": { "value": 20,                "source_text": "20",             "confidence": 0.99 },
      "unit":     { "value": "Packung",         "source_text": "Packungen",      "confidence": 0.98 }
    },
    {
      "product":  { "value": "Toner HP 156B schwarz", "source_text": "schwarze Toner HP 156B", "confidence": 0.95 },
      "quantity": { "value": 5,                       "source_text": "5",                      "confidence": 0.99 },
      "unit":     { "value": "Stück",                 "source_text": "Stück",                  "confidence": 0.99 }
    },
    {
      "product":  { "value": "Ordner Blau", "source_text": "Ordner in Blau", "confidence": 0.90 },
      "quantity": { "value": 10,            "source_text": "10",             "confidence": 0.99 },
      "unit":     { "value": null,          "source_text": null,             "confidence": 0.0 }
    }
  ]
}
```

Der Firmenname stammt aus der E-Mail-Domain und gilt erst nach dem Abgleich mit dem Kundenstamm als bestätigt (FA-16). Die Einheit der Ordner steht nicht im Text und ist deshalb `null` (FA-09).

### 5.4 Fehlerbehandlung

| Fall | Reaktion |
|---|---|
| Antwort verletzt das Schema | Einmal erneut anfragen. Danach `review_required` mit Prüfung „Extraktion fehlgeschlagen“. |
| Ollama nicht erreichbar | `503` an n8n, n8n wiederholt |
| Konfidenz unter Schwellenwert (Startwert 0,7) | Wert wird übernommen, aber in der Prüfansicht markiert und als Warnung protokolliert |

---

## 6. Stammdatenabgleich (intern: RapidFuzz und Sentence Transformers)

Keine Netzwerkschnittstelle, sondern Python-Bibliotheken innerhalb von Modul 4.

| Schritt | Verfahren | Ergebnis |
|---|---|---|
| Kunde | E-Mail-Domain exakt, sonst Name mit RapidFuzz | `customer_id` oder „Kunde unbekannt“ |
| Niederlassung | Lieferort gegen `postal_area.city` der Niederlassungen des Kunden (RapidFuzz) | `branch_id` oder Warnung |
| Artikel, Stufe 1 | RapidFuzz gegen `article.name` und `article_alias.alias_text` | `fuzzy_score` (0–1) |
| Artikel, Stufe 2 | Sentence Transformers (mehrsprachiges Modell, z. B. `paraphrase-multilingual-MiniLM-L12-v2`) gegen `article.name` und `article_alias.alias_text`; die Artikelvektoren werden beim Start berechnet | `semantic_score` (0–1) |
| Gesamtwert | `total_score = 0,5 × fuzzy_score + 0,5 × semantic_score` | Kandidatenliste in `match_candidate`, Gesamtwert berechnet in der Sicht `v_match_candidate` |

| Regel (Startwerte, Anpassung nach Evaluation) | `match_status` | BPMN-Folge |
|---|---|---|
| Bester Kandidat ≥ 0,85 und Abstand zum zweiten ≥ 0,10 | `matched` | fehlerfrei, sofern alle anderen Prüfungen bestehen |
| Mehrere Kandidaten ≥ 0,70 | `ambiguous` | *Bestellung zur Prüfung melden* |
| Kein Kandidat ≥ 0,70 | `not_found` | *Bestellung zur Prüfung melden* |

Ein mehrsprachiges Modell ist nötig, weil die Bestellungen deutsch sind, die Artikelbeschreibungen in UCI Online Retail II aber englisch.

---

## 7. S4 – ERP-Simulation (Order Service ↔ ERP)

### 7.1 ERP-Status prüfen

`GET /erp/v1/orders?source_order_id=1042`

| Ergebnis | Antwort |
|---|---|
| Auftrag vorhanden | `200` mit Auftrag (siehe 7.3) |
| Nicht vorhanden | `404` |

### 7.2 Auftrag anlegen

`POST /erp/v1/orders`

| Header | Pflicht | Beschreibung |
|---|---|---|
| `Content-Type: application/json` | ja | |
| `Idempotency-Key` | ja | z. B. `order-1042`. Gleicher Schlüssel → keine zweite Buchung (FA-36). |

**Anfrage**

```json
{
  "source_order_id": 1042,
  "customer_id": "K-1042",
  "delivery_branch_id": 3,
  "delivery_date": "2026-12-15",
  "items": [
    { "position": 1, "article_number": "ART-1001", "quantity": 20, "unit": "Packung", "unit_price": 4.89 },
    { "position": 2, "article_number": "ART-2156", "quantity": 5,  "unit": "Stück",   "unit_price": 54.90 },
    { "position": 3, "article_number": "ART-3010", "quantity": 10, "unit": "Stück",   "unit_price": 2.49 }
  ]
}
```

**Bestellung validieren** (BPMN, Pool ERP-System): Die ERP-Simulation prüft Pflichtfelder, bekannte Kunden-, Niederlassungs- und Artikelnummern sowie Mengen größer 0.

**Rückmeldung an die KI**

| Fall | Antwort | Fehlerart im Order Service |
|---|---|---|
| Angelegt | `201` mit `erp_order_number`, `received_at`, `total_net` | – |
| Gleicher `Idempotency-Key` erneut | `200` mit derselben Auftragsnummer | – |
| Daten ungültig | `422` mit Fehlerformat | `business` |
| Simulierter Systemfehler (für Tests einstellbar) | `503` | `technical` |
| Keine Antwort innerhalb von 10 Sekunden | – | `technical` |

**Antwort `201 Created`**

```json
{
  "erp_order_number": "ERP-2026-000123",
  "source_order_id": 1042,
  "received_at": "2026-12-14T09:41:07+01:00",
  "total_net": 397.20
}
```

### 7.3 Auftrag abfragen

`GET /erp/v1/orders/{erp_order_number}` liefert den gespeicherten Auftrag. Dient zur Kontrolle in Tests und in der Präsentation.

### 7.4 Statusprüfung des Dienstes

`GET /erp/v1/health` → `200` mit `{ "status": "ok" }`

---

## 8. S5 – Oberfläche (Streamlit ↔ Order Service)

| Funktion | BPMN (Lane Mitarbeiter) | Endpunkt | Anforderungen |
|---|---|---|---|
| Arbeitsliste | *Bestellung prüfen* | `GET /orders?status=review_required` | FA-29 |
| Prüfansicht: Daten, Prüfprotokoll, Kandidaten | *Bestellung prüfen* | `GET /orders/{id}` | FA-30 |
| Prüfansicht: Originaldokument | *Bestellung prüfen* | `GET /orders/{id}/source` | FA-30 |
| Kopfdaten korrigieren | *Bestellung korrigieren*, *Fehler beheben* | `PATCH /orders/{id}` | FA-31 |
| Position korrigieren, Artikel auswählen | *Bestellung korrigieren*, *Fehler beheben* | `PATCH /orders/{id}/items/{item_id}` | FA-31 |
| Freigeben oder ablehnen | *Bestellung freigeben?* | `POST /orders/{id}/decision` | FA-31 |
| Liste der Übertragungsfehler | *Übertragungsfehler prüfen* | `GET /orders?status=transmission_failed` | FA-35 |
| Erneut freigeben oder als nicht übertragbar markieren | *Fehler behebbar?* | `POST /orders/{id}/transmission-decision` | FA-37 |
| Bestellübersicht | – | `GET /orders` mit Filtern `status`, `customer_id`, `from`, `to` | FA-41 |
| Dashboard | – | `GET /metrics?from=…&to=…` | FA-38, FA-39, FA-40 |

Jede Aktion wird in `review_action` gespeichert (FA-32).

### 8.1 Artikel aus Kandidatenliste wählen

`PATCH /orders/1042/items/3`

```json
{ "article_id": 3010, "user_name": "m.mueller" }
```

### 8.2 Bestellung freigeben oder ablehnen

`POST /orders/1042/decision`

```json
{ "decision": "approve", "user_name": "m.mueller", "comment": "Ordner breit (8 cm) gewählt" }
```

| `decision` | Verhalten | Antwort-Status |
|---|---|---|
| `reject` | Bestellung ablehnen | `rejected` |
| `approve` | *Bestellung zurück an die KI-Anwendung*: Qualitätsprüfung läuft erneut (`run_no` + 1) | `approved` → Webhook S6, oder erneut `review_required` mit den offenen Prüfungen |

### 8.3 Übertragungsfehler entscheiden

`POST /orders/1042/transmission-decision`

```json
{ "action": "release", "user_name": "m.mueller", "comment": "Artikelnummer korrigiert" }
```

| `action` | BPMN | Antwort-Status |
|---|---|---|
| `release` | *Bestellung erneut zur Übertragung freigeben* | `approved` → Webhook S6 |
| `not_transmittable` | *als nicht übertragbar markieren*, *Fehler und Begründung dokumentieren* (`comment` ist Pflicht) | `not_transmittable` |

### 8.4 Kennzahlen

`GET /metrics?from=2026-12-07&to=2026-12-11`

```json
{
  "period": { "from": "2026-12-07", "to": "2026-12-11" },
  "orders_total": 120,
  "orders_by_channel": { "email": 52, "pdf": 34, "excel": 26, "txt": 8 },
  "auto_processed": 46,
  "manual_review": 9,
  "rejected": 4,
  "import_failed": 3,
  "automation_rate": 0.38,
  "automation_by_day": { "2026-12-07": 0.36, "2026-12-08": 0.41, "2026-12-09": 0.35, "2026-12-10": 0.40, "2026-12-11": 0.38 },
  "median_lead_time_minutes": { "auto": 0.3, "manual": 41 },
  "saved_hours": 6.1,
  "saved_cost_eur": 215,
  "exception_rate": 0.45,
  "error_types": { "article": 18, "quantity": 14, "date": 12, "customer_location": 9, "order_type": 6, "unreadable_file": 3, "instruction": 1 },
  "transmission": { "transmitted": 101, "already_in_erp": 2, "retries": 5, "failed": 0, "not_transmittable": 1 },
  "erp_transmission": { "hit": 101, "total": 101 },
  "manually_corrected_fields_rate": 0.05,
  "cleaning_operations": 284,
  "master_data_match_rate": 0.93,
  "test_run": {
    "import": { "hit": 117, "total": 117 },
    "extraction": { "hit": 1012, "total": 1124 },
    "required_fields": { "hit": 52, "total": 54 },
    "master_data": { "hit": 352, "total": 378 },
    "error_detection": { "hit": 58, "total": 63 },
    "false_alarms": { "hit": 7, "total": 72 },
    "automation_clean": { "hit": 46, "total": 54 }
  }
}
```

Alle Werte beziehen sich auf Bestellungen, deren `orders.received_at` im gewählten Zeitraum liegt. Werte unter `test_run` gelten nur für Bestellungen mit Eintrag in `ground_truth` (violette Kacheln); derselbe Vergleich läuft auch in Pytest. Die Ampel berechnet das Dashboard aus `hit ÷ total` und den Schwellen in `Dashboard_KPIs_Design.md`.

| Anzeige im Dashboard | Feld | Quelle | Berechnung |
|---|---|---|---|
| Bestellungen je Kanal | `orders_total`, `orders_by_channel` | `orders.source_channel` | Anzahl Bestellungen, gesamt und je Kanal |
| Automatisierung, Automatisierung je Tag | `auto_processed`, `automation_rate`, `automation_by_day` | `orders.status`, `review_action.order_id` | automatisch verarbeitet = Status `transmitted` und kein Eintrag in `review_action`; Quote = automatisch verarbeitet ÷ `orders_total`; je Tag nach `DATE(received_at)` |
| Offen in Prüfung | `manual_review` | `orders.status` | Anzahl mit Status `review_required` |
| – | `rejected`, `import_failed` | `orders.status` | Anzahl mit Status `rejected` bzw. `import_failed` |
| Durchlaufzeit automatisch, manuell | `median_lead_time_minutes` | `process_event.status_to`, `process_event.created_at`, `review_action.order_id` | je übertragener Bestellung: Zeit vom ersten Eintrag in `process_event` bis `status_to` = `transmitted`; Median getrennt nach ohne und mit Eintrag in `review_action` |
| Kostenersparnis | `saved_hours`, `saved_cost_eur` | `auto_processed`, Einstellungen `MINUTES_PER_ORDER` und `HOURLY_RATE_EUR` | Stunden = automatisch verarbeitet × Minuten je Bestellung ÷ 60; Euro = Stunden × Stundensatz |
| Ausnahmequote (FA-39) | `exception_rate` | `process_event.status_to` | Bestellungen mit mindestens einem `status_to` = `review_required` ÷ `orders_total` |
| Warum Bestellungen in die Prüfung gehen | `error_types` | `validation_check.check_type`, `validation_check.severity`; `orders.status` | Anzahl Befunde mit Schweregrad `warning` oder `error`, zusammengefasst nach Gruppe (Tabelle unten); „Datei unlesbar“ = Anzahl mit Status `import_failed` |
| ERP-Übertragung | `erp_transmission`, `transmission` | `process_event.status_to`, `orders.status`, `erp_transmission.already_in_erp`, `erp_transmission.attempt_no` | hit = Status `transmitted`; total = Bestellungen mit `status_to` = `auto_approved` oder `approved`; Wiederholungen = Versuche mit `attempt_no` > 1 |
| Manuell korrigierte Felder | `manually_corrected_fields_rate` | `review_action.action_type`, `order_item.order_id` | Anzahl `correct` ÷ ausgelesene Felder (3 je Bestellung + 3 je Position) |
| Automatisch korrigierte Angaben | `cleaning_operations` | `validation_check.severity` | Anzahl Einträge mit Schweregrad `info` |
| Trefferquote Stammdatenabgleich (FA-39) | `master_data_match_rate` | `orders.customer_id`, `orders.branch_id`, `order_item.match_status` | zugeordnet ÷ zuzuordnen (Kunde und Lieferort je Bestellung, jede Position); zugeordnet = Wert gesetzt bzw. `match_status` = `matched` |
| Import (PZ-01) | `test_run.import` | `orders.status`, `ground_truth.expected_json` | lesbare Testbestellungen (Soll-Status ≠ `import_failed`), davon ohne Status `import_failed` |
| Extraktion (PZ-02) | `test_run.extraction` | `extraction.raw_response` (letzter Eintrag je Bestellung), `ground_truth.expected_json`, `customer.name`, `customer_branch` | Vergleich je Feld wie `src/evaluate_extraction.py`; total ohne nicht prüfbare Felder |
| Pflichtfelder (PZ-03) | `test_run.required_fields` | `orders.customer_id`, `orders.branch_id`, `orders.delivery_date`, `order_item.article_id`, `order_item.quantity`, `order_item.unit` | nur fehlerfreie Testbestellungen; befüllte Pflichtfelder ÷ alle Pflichtfelder |
| Stammdatenabgleich (PZ-04) | `test_run.master_data` | `orders.customer_id`, `orders.branch_id`, `order_item.article_id` → `article.article_number`, `ground_truth.expected_json` | Werte gleich Soll ÷ Soll-Werte, die nicht leer sind |
| Fehlererkennung (PZ-05) | `test_run.error_detection` | `validation_check.check_type` (`warning`, `error`), `ground_truth.expected_json.expected_findings` | erwartete Befunde, die als `check_type` vorkommen ÷ alle erwarteten Befunde |
| Fehlalarme (PZ-08) | `test_run.false_alarms` | wie PZ-05 | gemeldete Befunde, die nicht erwartet sind ÷ alle gemeldeten Befunde |
| Automatisierung fehlerfreier Bestellungen (PZ-06) | `test_run.automation_clean` | `orders.status`, `review_action.order_id`, `ground_truth.expected_json.expected_findings` | fehlerfreie Testbestellungen mit Status `transmitted` ohne Eintrag in `review_action` ÷ alle fehlerfreien Testbestellungen |

| Gruppe in `error_types` | Fehlercodes |
|---|---|
| `article` (Artikel) | `no_items`, `unknown_article`, `ambiguous_article`, `article_number_name_conflict`, `duplicate_position` |
| `quantity` (Menge) | `missing_quantity`, `quantity_not_positive`, `quantity_too_high`, `unit_mismatch`, `ambiguous_number_format` |
| `date` (Datum) | `missing_delivery_date`, `date_in_past`, `date_unclear`, `date_invalid`, `date_too_short_notice` |
| `customer_location` (Kunde, Lieferort) | `unknown_customer`, `sender_customer_mismatch`, `forwarded_customer_unconfirmed`, `unknown_delivery_location`, `delivery_location_other_customer`, `multiple_delivery_locations` |
| `order_type` (Doppelt, Nachtrag, Storno) | `duplicate_order`, `supplement_order`, `cancellation`, `not_an_order` |
| `unreadable_file` (Datei unlesbar) | `unreadable_file` |
| `instruction` (Anweisung) | `suspicious_instruction` |

---

## 9. S6 – Webhook an n8n (Order Service → n8n)

Wird ausgelöst, wenn eine Bestellung durch einen Mitarbeiter den Status `approved` erhält (nach erneuter Qualitätsprüfung oder erneuter Freigabe zur Übertragung). n8n startet daraufhin Workflow B (ERP-Übertragung).

`POST http://localhost:5678/webhook/order-approved`

```json
{
  "order_id": 1042,
  "status": "approved",
  "trigger": "release",
  "user_name": "m.mueller",
  "timestamp": "2026-12-14T10:05:00+01:00"
}
```

`trigger` ist `approve` (nach manueller Prüfung) oder `release` (nach Übertragungsfehler). Antwortet n8n nicht, versucht der Order Service den Aufruf erneut. Die Bestellung bleibt bis dahin im Status `approved` und ist in der Bestellübersicht sichtbar.
