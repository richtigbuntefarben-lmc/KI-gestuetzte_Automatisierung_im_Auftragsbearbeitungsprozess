# Systemarchitektur – Intelligent Order Processing

**Projekt:** KI-gestützte Automatisierung eines betrieblichen Auftragsbearbeitungsprozesses
**Phase:** 3 – Systemarchitektur und Datenmodell
**Grundlage:** Soll-Prozess (BPMN) · Technologiefluss · funktionale Anforderungen FA-01 bis FA-42, TA-01
**Zugehörige Dokumente:** [interfaces.md](interfaces.md) · [architecture.png](architecture.png) · [data-model.png](data-model.png)

---

## 1. Überblick

Die Anwendung nimmt Kundenbestellungen aus E-Mails, PDF-Dokumenten und Excel-Dateien entgegen. Sie liest die Rohdaten aus, extrahiert die Bestelldaten mit einem lokal betriebenen LLM (Qwen über Ollama), bereinigt sie, gleicht sie mit den Stammdaten ab und führt eine Qualitätsprüfung durch. Fehlerfreie Bestellungen werden an ein simuliertes ERP-System übertragen. Alle anderen werden einem Mitarbeiter zur Prüfung vorgelegt. Kennzahlen werden bei jedem Statuswechsel erfasst und mit einer Ground Truth bewertet.

![Systemarchitektur](architecture.png)

Die Architektur folgt den Pools und Lanes des Soll-Prozesses:

| BPMN | Architektur |
|---|---|
| Pool **Kunde** | Eingangskanäle E-Mail, PDF, Excel, Textdatei (S1) |
| Lane **KI-Anwendung** | n8n (Ablaufsteuerung) und Order Service (Fachlogik) |
| Lane **Mitarbeiter** | Streamlit-Oberfläche (Arbeitsliste, Prüfansicht, Übertragungsfehler) |
| Pool **ERP-System** | ERP-Simulation mit eigener Datenbank (S4) |

---

## 2. Architekturentscheidungen

| Nr. | Entscheidung | Begründung |
|---|---|---|
| AE-01 | Die gesamte Fachlogik liegt in einem zentralen **Order Service** (Python) mit REST-API (FastAPI). | n8n und Streamlit nutzen dieselbe Schnittstelle. Die Logik ist an einer Stelle gebündelt und mit Pytest testbar. |
| AE-02 | **n8n** steuert den Ablauf (Trigger, Reihenfolge, Warten und Wiederholen, Benachrichtigung), enthält aber keine Fachregeln. | Der Ablauf bleibt sichtbar und änderbar. Die Wartezeit zwischen Übertragungsversuchen (BPMN-Zeitereignis „Warten“) wird mit dem Wait-Knoten von n8n umgesetzt, ohne den Order Service zu blockieren. |
| AE-03 | Als LLM dient **Qwen, lokal betrieben über Ollama**. | Bestelldaten verlassen den Rechner nicht (Datenschutz). Keine laufenden API-Kosten. Ollama kann die Ausgabe auf ein JSON-Schema festlegen. |
| AE-04 | Das LLM wird **nur für die Extraktion** eingesetzt. Abgleich, Qualitätsprüfung und Statusvergabe sind **regelbasiert**. | Ergebnisse bleiben nachvollziehbar und reproduzierbar. Kunden-IDs, Artikelnummern und Preise kommen ausschließlich aus den Stammdaten (FA-09, FA-16). |
| AE-05 | Der Stammdatenabgleich arbeitet **zweistufig**: **RapidFuzz** für ähnliche Schreibweisen, **Sentence Transformers** (Hugging Face) für ähnliche Bedeutung. | RapidFuzz erkennt Tippfehler („Kopierpaper“). Sentence Transformers erkennen Umschreibungen und Sprachunterschiede, z. B. deutsche Bestelltexte gegenüber englischen Artikelbeschreibungen in UCI Online Retail II. |
| AE-06 | Nach einer manuellen Korrektur läuft die **Qualitätsprüfung erneut**, bevor übertragen wird. | So sieht es der Soll-Prozess vor („Bestellung zurück an die KI-Anwendung“). Korrekturen werden mit denselben Regeln geprüft wie automatisch verarbeitete Bestellungen. |
| AE-07 | Vor jeder Übertragung wird der **ERP-Status geprüft** („Bestellung im ERP vorhanden?“). Zusätzlich sendet der Order Service einen **Idempotency-Key**. | Doppelbuchungen werden zweifach verhindert: fachlich durch die Prüfung im BPMN, technisch durch den Schlüssel (FA-36). |
| AE-08 | Übertragungsfehler werden nach **Fehlerart** unterschieden: technisch (ERP nicht erreichbar, `503`, Zeitüberschreitung) oder fachlich (`422`). | Technische Fehler werden automatisch wiederholt, fachliche gehen direkt an den Mitarbeiter. Das entspricht den Gateways „Technischer Fehler?“ und „Maximale Anzahl Übertragungsversuche erreicht?“. |
| AE-09 | Alle Daten liegen in einer relationalen **SQL-Datenbank (MySQL 8)** in der **dritten Normalform**. Das Schema steht in `data/schema.sql`. Stammdaten werden mit **Pandas** aus **UCI Online Retail II** (oder einer anderen Quelle) geladen. | MySQL ist im Team bekannt und läuft auf allen Rechnern. Abfragen und Kennzahlen per SQL. Berechnete Werte werden nicht gespeichert, sondern in Sichten ermittelt. |
| AE-10 | Die **ERP-Simulation** ist ein eigener Dienst (FastAPI) mit eigener SQL-Datenbank (ERP-Datenbank). | Bildet eine echte Systemgrenze nach. Der Order Service kennt das ERP nur über die REST-Schnittstelle. |
| AE-11 | **Kennzahlen entstehen automatisch** aus jedem Statuswechsel (Tabelle `process_event`). | Entspricht „Kennzahlen speichern“ im BPMN, gilt aber für **alle** Pfade, auch für abgelehnte, bereits vorhandene und nicht übertragbare Bestellungen. |
| AE-12 | Für jede Testbestellung wird ein **Soll-Ergebnis (Ground Truth)** gespeichert. | Die Qualität von Extraktion und Abgleich wird messbar und kann im Dashboard und mit Pytest ausgewertet werden. |

---

## 3. Komponenten

| Komponente | Aufgabe | Technologie | Anforderungen |
|---|---|---|---|
| **Eingangskanäle** | Bestellungen kommen per E-Mail oder als PDF-/Excel-/Text-Datei im Eingangsordner an. | IMAP, Dateisystem | FA-01, FA-02, FA-03, FA-03A |
| **n8n** | Löst die Verarbeitung aus, ruft den Order Service auf, wartet zwischen Übertragungsversuchen, benachrichtigt Mitarbeiter. | n8n | FA-37, FA-42 |
| **Order Service – REST-API** | Einheitlicher Zugang für n8n und die Oberfläche. Meldet sich per Webhook bei n8n, wenn ein Mitarbeiter eine Bestellung freigegeben hat. | FastAPI | – |
| 1 Import & Eingangsprüfung | Liest E-Mail, PDF, Excel und TXT ein, erzeugt Rohdaten als JSON, legt das Original ab, prüft die Eingabedaten (lesbar, nicht leer, unterstütztes Format), berechnet einen Inhalts-Hash. | Python, pypdf, OpenPyXL | FA-01, FA-02, FA-03, FA-3A, FA-04, FA-05 |
| 2 KI-Extraktion | Übergibt die Rohdaten mit dem Extraktionsprompt an das LLM, prüft die Antwort gegen das JSON-Schema, speichert Textstelle und Konfidenz je Wert. | Qwen über Ollama, Prompt Engineering | FA-07, FA-08, FA-09, TA-01 |
| 3 Bereinigung | Vereinheitlicht Datum, Mengen, Einheiten, Produktbezeichnungen und Orte. Korrigiert offensichtliche Tippfehler. | Pandas | FA-10, FA-11, FA-12, FA-13, FA-14 |
| 4 Stammdatenabgleich | Ordnet Kunde, Niederlassung und Artikel zu, übernimmt Preise, erstellt Kandidatenlisten bei Mehrdeutigkeit. | SQL, RapidFuzz, Sentence Transformers | FA-15, FA-16, FA-17, FA-18, FA-19, FA-20 |
| 5 Qualitätsprüfung | Prüft Pflichtfelder, Mengen, Datum, Duplikate, Ergänzungen und Widersprüche, schreibt das Prüfprotokoll und entscheidet „Bestellung fehlerfrei?“. | Python (Regelwerk) | FA-21, FA-22, FA-23, FA-24, FA-25, FA-26, FA-27, FA-28 |
| 6 ERP-Übergabe | Prüft den ERP-Status, überträgt, wertet die Rückmeldung aus, bestimmt die Fehlerart und zählt die Versuche. | HTTP-Client | FA-34, FA-35, FA-36, FA-37 |
| 7 Kennzahlen & Evaluation | Berechnet Prozess- und Qualitätskennzahlen und vergleicht Ergebnisse mit der Ground Truth. | SQL, Pandas | FA-38, FA-39 |
| **Qwen / Ollama** | Extrahiert strukturierte Bestelldaten aus den Rohdaten. | Ollama (lokal) | FA-07 |
| **Sentence Transformers** | Berechnet Vektoren für Artikelbeschreibungen und Bestellpositionen. | Hugging Face (lokal) | FA-18, FA-19 |
| **Order-Datenbank** | Stammdaten, Bestellungen, Prüfprotokoll, Ereignisse, Ground Truth. | SQL (MySQL 8) | – |
| **Stamm- und Testdaten** | Artikel und Kunden aus UCI Online Retail II (oder anderer Quelle), Testbestellungen, Soll-Ergebnisse. | Pandas | – |
| **Streamlit-Oberfläche** | Arbeitsliste, Prüfansicht mit Original, Korrektur und Freigabe, Übertragungsfehler, Dashboard, Bestellübersicht. | Streamlit | FA-29, FA-30, FA-31, FA-32, FA-40, FA-41 |
| **ERP-Simulation** | Nimmt Bestellungen entgegen, validiert sie und meldet Auftragsnummer oder Fehler zurück. | FastAPI, SQL (MySQL 8, ERP-Datenbank) | FA-33 |

---

## 4. Zuordnung Soll-Prozess (BPMN) → Architektur

### 4.1 Lane KI-Anwendung

| BPMN-Element | Komponente | Schnittstelle | Status danach |
|---|---|---|---|
| Startereignis *Bestellung Eingang* | n8n-Trigger (IMAP / Eingangsordner) | S1 | – |
| *Bestellung importieren* | Modul 1 | `POST /orders/import` | `imported` |
| *Eingabedaten validieren* | Modul 1 (Eingangsprüfung) | `POST /orders/import` | `imported` oder `import_failed` |
| *Bestelldaten extrahieren (LLM)* | Modul 2, Qwen / Ollama | `POST /orders/{id}/process`, S3 | `extracted` |
| *Daten bereinigen und standardisieren* | Modul 3 | `POST /orders/{id}/process` | – |
| *Kunden- und Produktdaten abgleichen* | Modul 4 | `POST /orders/{id}/process` | – |
| *Qualitätsprüfung durchführen* | Modul 5 | `POST /orders/{id}/process` | – |
| Gateway *Bestellung fehlerfrei?* – Ja | Modul 5 | – | `auto_approved` bzw. `approved` |
| Gateway *Bestellung fehlerfrei?* – Nein → *Bestellung zur Prüfung melden* | Modul 5, Arbeitsliste, Benachrichtigung über n8n | S5 | `review_required` |
| *ERP Status prüfen* | Modul 6 | `POST /orders/{id}/transmit` → `GET /erp/v1/orders?source_order_id=…` | – |
| Gateway *Bestellung im ERP vorhanden?* – Ja → *Bestellung erfolgreich übertragen markieren* | Modul 6 | – | `transmitted` |
| *Bestellung an ERP übertragen* | Modul 6 | `POST /erp/v1/orders` (S4) | – |
| *ERP-Rückmeldung empfangen* | Modul 6 | Antwort von S4 | – |
| Gateway *Übertragung erfolgreich?* – Ja → *Bestellung erfolgreich übertragen* | Modul 6 | – | `transmitted` |
| *Kennzahlen speichern* | Modul 7 (automatisch bei jedem Statuswechsel) | – | – |
| *Fehlerart bestimmen* | Modul 6 (HTTP-Code der Rückmeldung) | – | – |
| Gateway *Technischer Fehler?* – Ja, Gateway *Max. Versuche erreicht?* – Nein → Zeitereignis *Warten* | Modul 6 zählt Versuche, n8n wartet | Antwort von `transmit` | `transmission_retry` |
| *Max. Versuche erreicht?* – Ja → *Fehler protokollieren* → *Mitarbeiter informieren* | Modul 6, Benachrichtigung über n8n | – | `transmission_failed` |
| Gateway *Technischer Fehler?* – Nein → *Mitarbeiter informieren* | Modul 6, Benachrichtigung über n8n | – | `transmission_failed` |

### 4.2 Lane Mitarbeiter

| BPMN-Element | Oberfläche | Schnittstelle (S5) | Status danach |
|---|---|---|---|
| *Bestellung prüfen* | Arbeitsliste, Prüfansicht | `GET /orders?status=review_required`, `GET /orders/{id}` | – |
| *Bestellung korrigieren* | Prüfansicht | `PATCH /orders/{id}`, `PATCH /orders/{id}/items/{item_id}` | – |
| Gateway *Bestellung freigeben?* – Nein → *Bestellung ablehnen* | Prüfansicht | `POST /orders/{id}/decision` (`reject`) | `rejected` |
| Gateway *Bestellung freigeben?* – Ja → *Bestellung zurück an die KI-Anwendung* | Prüfansicht | `POST /orders/{id}/decision` (`approve`) → erneute Qualitätsprüfung | `approved` oder erneut `review_required` |
| *Übertragungsfehler prüfen* | Ansicht Übertragungsfehler | `GET /orders?status=transmission_failed` | – |
| Gateway *Fehler behebbar?* – Ja → *Fehler beheben* → *Bestellung erneut zur Übertragung freigeben* | Ansicht Übertragungsfehler | `PATCH …`, `POST /orders/{id}/transmission-decision` (`release`) | `approved`, weiter bei *ERP Status prüfen* |
| Gateway *Fehler behebbar?* – Nein → *Bestellung als nicht übertragbar markieren* → *Fehler und Begründung dokumentieren* | Ansicht Übertragungsfehler | `POST /orders/{id}/transmission-decision` (`not_transmittable`) | `not_transmittable` |

### 4.3 Pool ERP-System

| BPMN-Element | Umsetzung |
|---|---|
| Startereignis (Nachricht) | `POST /erp/v1/orders` |
| *Bestellung empfangen* | ERP-Simulation nimmt die Anfrage an |
| *Bestellung validieren* | Prüft Pflichtfelder, Artikelnummern und Mengen → bei Fehlern `422` |
| *Rückmeldung an die KI* | Antwort `201` mit Auftragsnummer bzw. Fehlerantwort |

---

## 5. Zuordnung Technologiefluss → Ergebnisse

| Ergebnis im Technologiefluss | Technologie / Methode | Wo beschrieben |
|---|---|---|
| Ist- und Sollprozess (BPMN) | Camunda Modeler | BPMN-Dateien im Repository |
| ER-Diagramm | ER-Modellierung | [data-model.png](data-model.png), Abschnitt 8 |
| Datenbankstruktur (SQL) | SQL (MySQL 8) | `data/schema.sql`, Abschnitt 8 |
| Stammdaten / Testbestellungen | Python / Pandas, UCI Online Retail II o. a. | Abschnitt 8.1, OP-02 |
| Extrahierte Rohdaten (JSON) | Python / pypdf / OpenPyXL | Modul 1, [interfaces.md](interfaces.md) Abschnitt 3 |
| Strukturierte Bestelldaten (JSON) | Qwen / Ollama, Extraktionsprompt (Prompt Engineering) | Modul 2, interfaces.md Abschnitt 5 |
| Bereinigte und validierte Bestelldaten | Python / SQL / RapidFuzz, Hugging Face / Sentence Transformers | Module 3–5, interfaces.md Abschnitt 6 |
| Bestellungen im ERP-System | FastAPI / REST | Modul 6, interfaces.md Abschnitt 7 |
| Automatisierter Gesamtprozess | n8n | Abschnitt 6, interfaces.md Abschnitt 4.5 |
| Dashboard / Qualitätskennzahlen | Streamlit / Pytest, Ground Truth | Modul 7, interfaces.md Abschnitt 8 |

---

## 6. Ablauf (Laufzeitsicht)

### 6.1 Standardfall – automatische Verarbeitung und Übertragung

```mermaid
sequenceDiagram
    autonumber
    participant K as Eingang (E-Mail/Datei)
    participant N as n8n
    participant O as Order Service
    participant L as Qwen / Ollama
    participant E as ERP-Simulation

    K->>N: neue Bestellung
    N->>O: POST /orders/import
    Note over O: Import, Rohdaten (JSON),<br/>Eingabedaten validieren
    O-->>N: Status "imported"
    N->>O: POST /orders/{id}/process
    O->>L: Rohdaten + Extraktionsprompt
    L-->>O: strukturierte Bestelldaten (JSON)
    Note over O: Bereinigung, Stammdatenabgleich,<br/>Qualitätsprüfung
    O-->>N: Status "auto_approved"
    N->>O: POST /orders/{id}/transmit
    O->>E: GET /erp/v1/orders?source_order_id=…
    E-->>O: nicht vorhanden
    O->>E: POST /erp/v1/orders
    E-->>O: 201 + Auftragsnummer
    O-->>N: Status "transmitted"
```

### 6.2 Technischer Übertragungsfehler mit Wiederholung

```mermaid
sequenceDiagram
    autonumber
    participant N as n8n
    participant O as Order Service
    participant E as ERP-Simulation

    N->>O: POST /orders/{id}/transmit
    O->>E: POST /erp/v1/orders
    E-->>O: 503 (technischer Fehler)
    O-->>N: "transmission_retry", retry_after_seconds
    Note over N: Warten (Wait-Knoten)
    N->>O: POST /orders/{id}/transmit
    O->>E: GET /erp/v1/orders?source_order_id=…
    E-->>O: nicht vorhanden
    O->>E: POST /erp/v1/orders
    E-->>O: 201 + Auftragsnummer
    O-->>N: Status "transmitted"
```

Ist die maximale Anzahl an Versuchen erreicht oder handelt es sich um einen fachlichen Fehler (`422`), setzt der Order Service den Status `transmission_failed`, protokolliert den Fehler, und n8n informiert den Mitarbeiter.

### 6.3 Manuelle Prüfung

1. Die Qualitätsprüfung findet ein Problem, z. B. mehrere passende Artikel für „Ordner Blau“. Status `review_required`.
2. n8n beendet den automatischen Ablauf für diese Bestellung und benachrichtigt den Mitarbeiter.
3. Der Mitarbeiter öffnet die Bestellung in der **Arbeitsliste**, prüft sie in der **Prüfansicht** (Original, erkannte Daten, markierte Probleme) und korrigiert sie.
4. **Ablehnen:** Status `rejected`, Ende.
5. **Freigeben:** Der Order Service führt die **Qualitätsprüfung erneut** durch.
   - fehlerfrei → Status `approved`, Webhook an n8n (S6), weiter bei *ERP Status prüfen*
   - weiterhin fehlerhaft → erneut `review_required`

### 6.4 Übertragungsfehler bearbeiten

1. Bestellungen mit Status `transmission_failed` erscheinen in der Ansicht **Übertragungsfehler**.
2. **Fehler behebbar:** Der Mitarbeiter korrigiert die Daten und gibt die Bestellung erneut zur Übertragung frei. Status `approved`, Webhook an n8n, weiter bei *ERP Status prüfen*.
3. **Nicht behebbar:** Der Mitarbeiter markiert die Bestellung als nicht übertragbar und dokumentiert Fehler und Begründung. Status `not_transmittable`, Ende.

---

## 7. Statusmodell

```mermaid
stateDiagram-v2
    [*] --> imported : Eingabedaten gültig
    [*] --> import_failed : Eingabedaten ungültig
    imported --> extracted : Extraktion erfolgreich
    imported --> review_required : Extraktion fehlgeschlagen
    extracted --> auto_approved : fehlerfrei
    extracted --> review_required : nicht fehlerfrei
    review_required --> approved : freigegeben und erneut fehlerfrei
    review_required --> review_required : freigegeben, weiterhin fehlerhaft
    review_required --> rejected : abgelehnt
    auto_approved --> transmitted : übertragen oder bereits im ERP
    approved --> transmitted : übertragen oder bereits im ERP
    auto_approved --> transmission_retry : technischer Fehler
    approved --> transmission_retry : technischer Fehler
    transmission_retry --> transmitted : erneuter Versuch erfolgreich
    transmission_retry --> transmission_failed : max. Versuche erreicht
    auto_approved --> transmission_failed : fachlicher Fehler
    approved --> transmission_failed : fachlicher Fehler
    transmission_failed --> approved : Fehler behoben, erneut freigegeben
    transmission_failed --> not_transmittable : nicht behebbar
    transmitted --> [*]
    rejected --> [*]
    not_transmittable --> [*]
    import_failed --> [*]
```

| Status | Bedeutung | BPMN | Anzeige |
|---|---|---|---|
| `imported` | Eingelesen, Eingabedaten gültig | *Bestellung importieren*, *Eingabedaten validieren* | In Bearbeitung |
| `import_failed` | Datei nicht lesbar, leer oder nicht unterstützt (FA-05) | *Eingabedaten validieren* (siehe Hinweis in Abschnitt 11) | Importfehler |
| `extracted` | Daten erkannt, Prüfung läuft | *Bestelldaten extrahieren* | In Bearbeitung |
| `auto_approved` | Fehlerfrei ohne manuellen Eingriff | *Bestellung fehlerfrei?* – Ja | Automatisch freigegeben |
| `review_required` | Prüfung durch Mitarbeiter nötig | *Bestellung zur Prüfung melden* | Manuelle Prüfung |
| `approved` | Fehlerfrei nach manueller Korrektur oder erneut zur Übertragung freigegeben | *Bestellung zurück an die KI-Anwendung*, *erneut zur Übertragung freigeben* | Freigegeben |
| `rejected` | Vom Mitarbeiter abgelehnt | *Bestellung ablehnen* | Abgelehnt |
| `transmission_retry` | Technischer Fehler, nächster Versuch geplant | Zeitereignis *Warten* | Übertragung wird wiederholt |
| `transmission_failed` | Fachlicher Fehler oder maximale Versuche erreicht | *Mitarbeiter informieren* | Übertragungsfehler |
| `transmitted` | Im ERP vorhanden, Auftragsnummer gespeichert | *Bestellung erfolgreich übertragen (markieren)* | Übertragen |
| `not_transmittable` | Dauerhaft nicht übertragbar, Begründung dokumentiert | *Bestellung als nicht übertragbar markieren* | Nicht übertragbar |

---

## 8. Datenmodell

![Datenmodell](data-model.png)

### 8.1 Stammdaten

Die Stammdaten werden mit Pandas aus **UCI Online Retail II** geladen (oder aus einer anderen Quelle, siehe OP-02). Der Datensatz enthält keine Firmennamen, E-Mail-Domains und Niederlassungen. Diese Felder werden **synthetisch ergänzt**.

| Tabelle | Inhalt | Herkunft | Anforderungen |
|---|---|---|---|
| `customer` | Kunde mit Name, E-Mail-Domain, Land | `customer_id`, `country` aus UCI; Name und Domain synthetisch | FA-15, FA-16 |
| `customer_branch` | Niederlassungen bzw. Lieferorte mit Straße und Hausnummer | synthetisch | FA-17 |
| `postal_area` | Postleitzahl und Ort je Land | echte Postleitzahlen und Orte | FA-14, FA-17 |
| `article` | Artikelnummer, Bezeichnung, optionale Merkmale (Kategorie, Farbe, Format), Einheit, Preis | `StockCode`, `Description`, `Price` aus UCI | FA-18, FA-20 |
| `article_alias` | Alternative Bezeichnungen, z. B. deutsche Übersetzungen und häufige Schreibweisen | manuell bzw. generiert | FA-13, FA-18 |
| `article_embedding` | Vektor je Artikel für den Bedeutungsvergleich | Sentence Transformers | FA-18, FA-19 |

### 8.2 Bestellungen

| Tabelle | Inhalt | Anforderungen |
|---|---|---|
| `orders` | Kopfdaten: Kanal, Original, Rohdaten (JSON), Absender, Status, Auftraggeber (Kunde), Lieferdatum, Lieferort (Niederlassung). `content_hash` dient der Duplikaterkennung, `related_order_id` verweist bei Ergänzungen auf die ursprüngliche Bestellung. | FA-04, FA-16, FA-17, FA-24, FA-25, FA-28 |
| `order_item` | Positionen, eindeutig über Bestellung und Positionsnummer: Originaltext, bereinigte Bezeichnung, Merkmale aus dem Bestelltext (Farbe, Format), Menge, Einheit, Artikel, Preis, Zuordnungsstatus, Textstelle und Konfidenz | FA-07, FA-11, FA-12, FA-13, FA-18, FA-19, FA-20, TA-01 |
| `match_candidate` | Mögliche Artikel mit Trefferwerten aus RapidFuzz und Sentence Transformers. Der Gesamtwert wird in der Sicht `v_match_candidate` berechnet. | FA-19 |

### 8.3 Verarbeitung, Protokoll und Kennzahlen

| Tabelle | Inhalt | Anforderungen |
|---|---|---|
| `extraction` | LLM-Rohantwort, Modell (z. B. `qwen2.5:7b`), Prompt-Version, Ergebnis der Schema-Prüfung | FA-08 |
| `validation_check` | Prüfprotokoll mit Prüfung, Ergebnis, Maßnahme, Schweregrad. Bezieht sich eine Prüfung auf eine Position, steht die `position_no` dabei. `run_no` unterscheidet erste Prüfung und Prüfung nach Korrektur. | FA-21, FA-22, FA-23, FA-24, FA-25, FA-26, FA-27 |
| `review_action` | Manuelle Aktionen mit Begründung, je Bestellung oder Position (`position_no`): `correct`, `select_article`, `approve`, `reject`, `release_retransmit`, `mark_not_transmittable` | FA-31, FA-32 |
| `erp_transmission` | Jeder Übertragungsversuch: Versuchsnummer, Ergebnis der ERP-Statusprüfung, HTTP-Code, Fehlerart, nächster Versuch und bei Erfolg die ERP-Auftragsnummer | FA-35, FA-36, FA-37 |
| `process_event` | Jeder Statuswechsel mit Zeitstempel und Auslöser (System oder Mitarbeiter) | FA-38, FA-39 |

### 8.4 Evaluation

| Tabelle | Inhalt | Anforderungen |
|---|---|---|
| `ground_truth` | Soll-Ergebnis je Testbestellung (erwartete Felder, Artikel, Mengen) | FA-39 |

### 8.5 ERP-Simulation (ERP-Datenbank)

| Tabelle | Inhalt | Anforderungen |
|---|---|---|
| `erp_order` | Empfangene und historische Aufträge mit Auftragsnummer, Kunde (Auftraggeber) und Niederlassung (Lieferort). `source_order_id` ermöglicht die ERP-Statusprüfung und verhindert Doppelbuchungen; bei historischen Aufträgen ist sie leer. | FA-33, FA-36 |
| `erp_order_item` | Positionen eines ERP-Auftrags. Der Gesamtbetrag wird in der Sicht `v_erp_order_total` berechnet. | FA-33 |

Zwischen Order-Datenbank und ERP-Datenbank gibt es **keinen Fremdschlüssel**. Die Verbindung entsteht nur über die REST-Schnittstelle (Auftragsnummer und `source_order_id`).

### 8.6 Normalisierung und Sichten

Das Schema erfüllt die **dritte Normalform**:

| Entscheidung | Begründung |
|---|---|
| Kein gespeicherter Gesamtwert in `match_candidate`, kein Gesamtbetrag in `erp_order` | Berechnete Werte hängen von anderen Nichtschlüsselattributen ab. Sie werden in Sichten ermittelt. |
| `validation_check` und `review_action` verweisen über `(order_id, position_no)` auf eine Position | Eine zusätzliche `item_id` würde `order_id` noch einmal bestimmen (transitive Abhängigkeit). |
| ERP-Positionen in eigener Tabelle `erp_order_item` | Keine mehrwertigen Angaben in einer Spalte. |
| ERP-Auftragsnummer nur in `erp_transmission` | Keine doppelte Speicherung. Die Bestellübersicht holt sie über die Sicht `v_order_overview`. |
| Postleitzahl und Ort in eigener Tabelle `postal_area` | Jede Kombination aus Land, Postleitzahl und Ort wird nur einmal gespeichert. Das Land gehört zum Schlüssel, weil Postleitzahlen nur innerhalb eines Landes eindeutig sind. Der Ort gehört dazu, weil in Deutschland eine Postleitzahl mehrere Gemeinden abdecken kann. |
| `customer_id` und `branch_id` in `orders` und `erp_order` | Auftraggeber und Lieferort sind getrennte Rollen, wie in ERP-Systemen üblich. Der Lieferort darf auch einer anderen Firma gehören (z. B. im Konzern). `branch_id` bestimmt deshalb nicht den Auftraggeber; es gibt keine transitive Abhängigkeit. Gehört der Lieferort nicht zum Auftraggeber, erzeugt die Prüfung eine Warnung. |
| Kein gespeicherter Idempotency-Key | Der Schlüssel wird aus der `order_id` gebildet (`order-1042`) und ist damit bereits bekannt. |
| Keine Tabelle für Artikelvektoren | Die Vektoren der 100 Artikel werden beim Start der Anwendung berechnet (etwa eine Sekunde). |
| `unit_price` in `order_item` | Preis zum Bestellzeitpunkt. Er bleibt erhalten, wenn sich der Artikelpreis später ändert. |
| JSON-Spalten (`raw_input`, `raw_response`, `request_payload`, `expected_json`) | Speichern Dokumente bzw. Protokolle, die nur als Ganzes gelesen und nie nach Einzelwerten abgefragt werden. |

| Sicht | Inhalt | Anforderungen |
|---|---|---|
| `v_match_candidate` | Kandidaten mit berechnetem Gesamtwert | FA-19 |
| `v_order_overview` | Bestellung, Kunde, Status, ERP-Auftragsnummer | FA-41 |
| `v_erp_order_total` | Gesamtbetrag je ERP-Auftrag | FA-33 |

---

## 9. Code-Struktur und lokaler Betrieb

```
src/
├── order_service/
│   ├── api/            # FastAPI-Endpunkte (/api/v1)
│   ├── importers/      # Import und Eingangsprüfung (pypdf, OpenPyXL)
│   ├── extraction/     # Ollama-Client, Extraktionsprompt, JSON-Schema
│   ├── cleaning/       # Bereinigung (Pandas)
│   ├── matching/       # RapidFuzz, Sentence Transformers
│   ├── validation/     # Qualitätsprüfung und Statusvergabe
│   ├── erp_client/     # ERP-Statusprüfung, Übertragung, Fehlerart
│   ├── metrics/        # Kennzahlen und Evaluation
│   └── db/             # Datenzugriff
├── erp_mock/           # ERP-Simulation (FastAPI)
└── ui/                 # Streamlit-Oberfläche
docs/                   # Dokumentation (u. a. architecture.md, interfaces.md)
data/
├── schema.sql          # Datenbankschema (MySQL 8)
├── inbox/              # Eingangsordner
├── _archive/            # Originaldokumente
├── master_data/        # UCI Online Retail II und synthetische Ergänzungen
└── ground_truth/       # Soll-Ergebnisse der Testbestellungen
n8n/                    # exportierte Workflows (JSON)
prompts/                # Extraktionsprompt (versioniert)
tests/                  # Pytest
```

| Dienst | Start | Port |
|---|---|---|
| MySQL 8 | MySQL-Server starten, einmalig `mysql -u root -p < data/schema.sql` | 3306 |
| Ollama mit Qwen | `ollama serve`, Modell z. B. `ollama pull qwen2.5:7b` | 11434 |
| Order Service | `uvicorn order_service.api.main:app` | 8000 |
| ERP-Simulation | `uvicorn erp_mock.main:app --port 8001` | 8001 |
| Streamlit | `streamlit run ui/app.py` | 8501 |
| n8n | `npx n8n` oder Docker | 5678 |

Konfiguration (Datenbankzugang, URLs, Ordner, Modellname, maximale Versuche, Wartezeit, Schwellenwerte, Zugangsdaten) liegt in einer `.env`-Datei, die **nicht** ins Repository gehört.

---

## 10. Qualität, Sicherheit und Datenschutz

- **Nachvollziehbarkeit:** Original, Rohdaten, LLM-Antwort, Prüfprotokoll, manuelle Aktionen und alle Statuswechsel werden gespeichert.
- **Keine erfundenen Daten:** Das LLM liefert nur, was im Text steht. Fehlende Werte sind `null`. Kunden-IDs, Artikelnummern und Preise kommen ausschließlich aus den Stammdaten.
- **Datenschutz:** LLM (Ollama) und Sentence Transformers laufen lokal. Bestelldaten verlassen das System nicht. Details folgen in Phase 12.
- **Zugangsdaten** nur in der `.env`-Datei.
- **Tests:** Prüfregeln, Endpunkte und der Gesamtablauf werden mit Pytest getestet. Die Qualität wird gegen die Ground Truth gemessen (Phase 11).

---

## 11. Hinweise zum Soll-Prozess (BPMN)

| Stelle | Hinweis |
|---|---|
| *Eingabedaten validieren* | Im BPMN folgt kein Gateway. Ungültige Eingaben (nicht lesbar, leer, falsches Format) brauchen einen eigenen Pfad, z. B. *Eingabedaten gültig?* – Nein → *Mitarbeiter informieren*. In der Architektur entspricht das dem Status `import_failed`. |
| *Kennzahlen speichern* | Steht nur auf dem Erfolgspfad. Technisch werden Kennzahlen bei jedem Statuswechsel erfasst (AE-11). Empfehlung: Aufgabe streichen und durch eine Textanmerkung ersetzen. |
| FA-37 (Wiederholung bei Fehlern) | Ist in der Anforderungsliste *Could*, im BPMN aber vollständig modelliert. Priorität angleichen. |

---

## 12. Offene Punkte

| Nr. | Frage | Optionen / nächster Schritt |
|---|---|---|
| OP-01 | Welches Qwen-Modell genau? | z. B. `qwen2.5:7b` oder kleiner bzw. größer, je nach Rechnerleistung. Auswahl anhand der Evaluation. |
| OP-02 | Stammdaten aus UCI Online Retail II oder eigene Büromaterial-Daten? | UCI enthält Geschenkartikel mit englischen Beschreibungen. Das Büromaterial-Beispiel der Projektdefinition (Kopierpapier, Toner, Ordner) passt nur, wenn entsprechende Artikel ergänzt werden. |
| OP-03 | Maximale Anzahl an Übertragungsversuchen und Wartezeit? | Vorschlag: 3 Versuche, 60 Sekunden Wartezeit, in der `.env` einstellbar |
| OP-04 | Schwellenwerte für Konfidenz und Artikelabgleich? | Startwerte siehe interfaces.md, Abschnitt 6. Anpassung nach Evaluation. |
| OP-05 | Benachrichtigung der Mitarbeiter? | Nur Arbeitsliste oder zusätzlich E-Mail über n8n |
