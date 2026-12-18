## Projektdefinition

**<u>KI-gestützte Automatisierung eines betrieblichen Auftragsbearbeitungsprozesses</u>**

**1. Ausgangssituation**

Ein mittelständisches Handelsunternehmen erhält täglich Kundenbestellungen in unterschiedlichen Formaten:

- E-Mails mit unstrukturiertem Text

- PDF-Dokumente

- Excel-Dateien

Die Mitarbeiter müssen die Bestellungen lesen, relevante Informationen extrahieren, Kundendaten und Artikelnummern überprüfen, Fehler korrigieren und die Bestellungen im ERP-System erfassen.

**2. Projektziel**

Entwicklung einer Anwendung, die den Auftragsbearbeitungsprozess durch den Einsatz von KI automatisiert.

Die Anwendung soll:

1.  Bestellungen aus unterschiedlichen Datenquellen importieren.

2.  Relevante Informationen mithilfe eines LLM extrahieren.

3.  Die extrahierten Daten bereinigen und standardisieren.

4.  Kunden- und Produktdaten mit bestehenden Stammdaten abgleichen.

5.  Fehler und widersprüchliche Angaben erkennen.

6.  Ausnahmefälle einem Mitarbeiter zur Prüfung vorlegen.

7.  Freigegebene Bestellungen über eine REST-API an ein simuliertes ERP-System übertragen.

8.  Prozess- und Qualitätskennzahlen erfassen und visualisieren.

**3. Projektphasen und Zeitplanung**

| **Phase** | **Aufgaben**                                                                                                      |     |
|-----------|-------------------------------------------------------------------------------------------------------------------|-----|
| 1         | Projektdefinition und Anforderungsanalyse                                                                         |     |
| 2         | Ist- und Sollprozess mit BPMN                                                                                     |     |
| 3         | Systemarchitektur und Datenmodell                                                                                 |     |
| 4         | Erstellung Testdaten <span class="mark">(Hugging Face? Oder anderen)</span>                                       |     |
| 5         | Datenimport und Datenextraktion                                                                                   |     |
| 6         | LLM-Integration <span class="mark">(Hugging Face? Oder anderen</span>)                                            |     |
| 7         | Datenbereinigung und <span class="mark">Validierung</span> <span class="mark">(Hugging Face? Oder anderen</span>) |     |
| 8         | ERP-Simulation und REST-API                                                                                       |     |
| 9         | Workflow-Automatisierung mit n8n                                                                                  |     |
| 10        | Benutzeroberfläche und Dashboard                                                                                  |     |
| 11        | Testing und Evaluation                                                                                            |     |
| 12        | Wirtschaftlichkeitsanalyse und Datenschutz                                                                        |     |
| 13        | GitHub-Dokumentation                                                                                              |     |
| 14        | Projektpräsentation                                                                                               |     |

**4. Konkretes Beispiel**

Von: <einkauf@Zipf-gmbh.de>

Guten tag

Wir benötigen 20 Packungen Kopierpaper A4, 5 Stück schwarze Toner HP 156B und 10 Ordner in Blau.

Bitte liefern Sie bi zum 15.12.2026 an unsere Niederlassung in Dortmund.

Daniel Zipf

**Durch KI generierte Daten**

{

"customer": "Zipf GmbH",

"delivery_date": "2026-12-15",

"delivery_location": "Dortmund",

"items": \[

{

"product": "Kopierpapier A4",

"quantity": 20

},

{

"product": "Toner HP 156B",

"quantity": 5

},

{

"product": "Ordner Blau",

"quantity": 10

}

\]

}

- Die KI darf fehlende Informationen nicht erfinden.

- Der Firmenname muss durch den Abgleich mit dem Kundenstamm bestätigt werden.

**Datenbereinigung:**

**Prüfung Ergebnis Maßnahme**

Kundendaten Kunde gefunden Kunden-ID zuordnen

Datum überprüfen gültig Standard anwenden/ Plausibilität wenn nötig: Klärung

Neue/alte Bestellung/Ergänzung ja/nein Status-Überprüfung/Klärung

Toner Artikel gefunden Artikel-ID zuordnen

Kopierpapier mehrere Artikel möglich Klärung

Ordner mehrere Artikel möglich Klärung

Mengenangaben gültig übernehmen

Preis nicht angegeben aus dem Stammdaten übernehmen

**5. Visualisierung**

Intelligent Order Processing

<u>Beispiel Dashboard:</u>

Anzahl der Bestellung

Automatisch verarbeitet

Manuelle Prüfung/Klärung

Automatisierungsgrad

Datenbereinigung

Bestellübersicht

Auftrag Kunde Status

…… …… …..

**6. Technologie Stacks**

Python Anwendungslogik

Pandas Datenbereinigung/Transformation

SQL/SQLite Stammdaten

LLM Informationsextraktion

JSON Datenaustausch

FastAPI Simulation ERP-Interface

BPMN Prozessmodellierung

Pytest Automatisierte Tests

Git/Github Versionsverwaltung

Streamlit Benutzeroberfläche

Office Dokumenenerstellung

<span class="mark">n8n Workflow</span>

<span class="mark">Hugging Face Transforms</span>

**7. Präsentation**

Readme Datei auf Englisch und vollständig:

Project overview, Business problem, solution, key features, system architecture, technology stack, installation, demo, security and privacy, <span class="mark">Evaluation and Results, Individual Contribution.</span>

## Projektrealisierung

### Vorbereitung

| **Nr.** | **Verantwortlich** | **Aufgabe**                                           |
|---------|--------------------|-------------------------------------------------------|
| 0.1     | Dozent             | Projektdefinition bereitstellen                       |
| 0.2     | Jeder TN           | Persönlichen GitHub-Account erstellen                 |
| 0.3     | Jeder TN           | Git installieren und konfigurieren                    |
| 0.4     | TN 1               | Gemeinsames GitHub-Repository erstellen               |
| 0.5     | TN 1               | Zugriffsrechte für TN 2, TN 3 und Dozenten einrichten |
| 0.6     | TN 2               | Verzeichnisstruktur im Repository anlegen             |
| 0.7     | TN 3               | README.md und .gitignore erstellen                    |
| 0.8     | Jeder TN           | Repository lokal klonen                               |
| 0.9     | Jeder TN           | Entwicklungsumgebung einrichten                       |
| 0.10    | Jeder TN           | GitHub-Zugriff durch einen eigenen Commit testen      |

**0.2. GitHub-Account erstellen:** [github.com/signup](https://github.com/signup?utm_source=chatgpt.com)

Da GitHub später als berufliches Portfolio dienen soll benutzt ein professioneller Benutzername.

**0.4. GitHub-Repository erstellen (TN 1):** Unter [github.com/new](https://github.com/new?utm_source=chatgpt.com) ein neues Repository mit:

| **Einstellung** | **Wert**                                                       |
|-----------------|----------------------------------------------------------------|
| Repository name | enterprise-ai-order-processing                                 |
| Description     | AI-powered enterprise order processing and workflow automation |
| Visibility      | Private                                                        |
| Add README      | Yes                                                            |
| Add .gitignore  | Python                                                         |
| License         | No license (vorläufig)                                         |

Das Repository während der Entwicklung privat, nach Abschluss kann es öffentlich gemacht werden.

Im Repository unter **Settings → Collaborators → Add people** die anderen Teilnehmer und den Dozenten einladen. Die eingeladenen Personen müssen die Einladung annehmen.

**0.3. Git installieren und konfigurieren**

Git herunterladen: [git-scm.com](https://git-scm.com/?utm_source=chatgpt.com)

Installation überprüfen:

git --version

Persönliche Git-Konfiguration vornehmen:

git config --global user.name "Vorname Nachname"

git config --global user.email "GitHub-E-Mail-Adresse"

Repository lokal klonen:

git clone https://github.com/BENUTZERNAME/enterprise-ai-order-processing.git

cd enterprise-ai-order-processing

BENUTZERNAME ist durch den GitHub-Benutzernamen des Repository-Eigentümers zu ersetzen.

**0.6. Repository-Struktur (TN 2)**

Folgende Verzeichnisstruktur:

```text
enterprise-ai-order-processing/
├── docs/             Projektdokumentation
├── data/             Test- und Stammdaten
├── src/              Python-Quellcode
├── erp/              ERP-Simulation und REST-API
├── workflows/        n8n-Workflows
├── dashboard/        Streamlit-Anwendung
├── tests/            Automatisierte Tests
├── presentation/     Projektpräsentation
├── README.md
├── .gitignore
├── requirements.txt
└── .env.example
```

Git akzeptiert keine leeren Verzeichnisse, daher in jedem leeren Verzeichnis eine Datei namens .gitkeep anlegen.

**0.7. README.md und .gitignore (TN 3)**

Die README-Datei soll als englischsprachige Vorlage angelegt und im Projektverlauf ergänzt werden:

\# Enterprise AI Integration – Intelligent Order Processing

\## Project Overview

\## Business Problem

\## Proposed Solution

\## Key Features

\## System Architecture

\## Technology Stack

\## Installation

\## Demonstration

\## Testing and Evaluation

\## Security and Data Privacy

\## Project Team and Contributions

Die bei der Repository-Erstellung erzeugte .gitignore überprüfen und ergänzen:

.env

.venv/

\_\_pycache\_\_/

\*.pyc

.ipynb_checkpoints/

.vscode/

.pytest_cache/

API-Schlüssel und Passwörter nicht auf GitHub speichern.

**0.9. Entwicklungsumgebung einrichten**

| **Software**       | **Zweck**              | **Bezugsquelle**                                                                |
|--------------------|------------------------|---------------------------------------------------------------------------------|
| Git                | Versionsverwaltung     | [git-scm.com](https://git-scm.com/?utm_source=chatgpt.com)                      |
| GitHub             | Gemeinsames Repository | [github.com](https://github.com/?utm_source=chatgpt.com)                        |
| Python             | Anwendungsentwicklung  | [python.org](https://www.python.org/?utm_source=chatgpt.com)                    |
| Visual Studio Code | Entwicklungsumgebung   | [code.visualstudio.com](https://code.visualstudio.com/?utm_source=chatgpt.com)  |
| BPMN Modeler       | Prozessmodellierung    | [Camunda Modeler](https://camunda.com/download/modeler/?utm_source=chatgpt.com) |

Weitere Komponenten wie FastAPI, Pandas, Streamlit, Pytest, n8n und das LLM erst später in den Projektphasen einrichten.

**<u>Gemeinsame GitHub-Arbeitsregeln</u>**

Jeder arbeitet mit einem eigenen Branch.

Beispiel für TN 1:

git checkout main

git pull origin main

git checkout -b tn1-phase01

Nach Bearbeitung einer Aufgabe:

git add .

git commit -m "Add business problem analysis"

git push -u origin tn1-phase01

Anschließend wird auf GitHub ein Pull Request erstellt. Nach Überprüfung werden die Änderungen in den main-Branch übernommen.

**Abnahme Vorbereitung**

**Checkliste – Projektvorbereitung**

- Projektdefinition bereitgestellt

- Alle GitHub-Accounts erstellt

- Git installiert und konfiguriert

- Gemeinsames Repository erstellt

- Zugriffsrechte eingerichtet

- Verzeichnisstruktur angelegt

- README.md erstellt

- .gitignore überprüft

- Entwicklungsumgebungen eingerichtet

- Repository von allen Teilnehmern lokal geklont

- Jeder Teilnehmer hat einen eigenen Commit erfolgreich übertragen

**Organisatorische Festlegungen:** Ich habe ein gemeinsames privates Repository, individuelle Branches, Visual Studio Code und eine englischsprachige GitHub-Dokumentation sind dabei. Die endgültige Lizenzierung durch die TN 🡪 vor der Veröffentlichung des Projekts.

### Phase 1: Projektdefinition und Anforderungsanalyse

**Aufgabenstellung**

Auf Grundlage der Projektdefinition erstellt jeder einen Teil des Lastenhefts.

| **Nr.** | **TN** | **Aufgabe**                                | **Erwartetes Ergebnis**  |
|---------|--------|--------------------------------------------|--------------------------|
| 1.1     | TN 1   | Betriebliche Ausgangssituation analysieren | Problembeschreibung      |
| 1.2     | TN 1   | Schwachstellen identifizieren              | Schwachstellenanalyse    |
| 1.3     | TN 1   | Stakeholder identifizieren                 | Stakeholderanalyse       |
| 1.4     | TN 1   | Ergebnisse zusammenführen                  | Vollständiges Lastenheft |
| 1.5     | TN 2   | Funktionale Anforderungen definieren       | Anforderungskatalog      |
| 1.6     | TN 2   | Funktionale Anforderungen priorisieren     | MoSCoW-Priorisierung     |
| 1.7     | TN 3   | Nichtfunktionale Anforderungen definieren  | Anforderungskatalog      |
| 1.8     | TN 3   | Projektumfang abgrenzen                    | Projektabgrenzung        |
| 1.9     | TN 3   | Messbare Projektziele definieren           | Zielkatalog              |

**Vorgaben**

- **TN 1:** Mindestens fünf Schwachstellen und fünf Stakeholder identifizieren.

- **TN 2:** 15–20 funktionale Anforderungen formulieren und priorisieren.

- **TN 3:** 6–10 nichtfunktionale Anforderungen und mindestens vier messbare Projektziele formulieren.

Die Ergebnisse kompakt und wenn möglich tabellarisch, fehlende Informationen durch nachvollziehbare Annahmen ergänzen.

**Abgabedokument auf GitHub:** docs/requirements.md

**B. Dokumentationsvorlagen (kein Muss)**

- **Betriebliche Ausgangssituation:** Beschreibung des bestehenden Auftragsbearbeitungs-prozesses und der damit verbundenen Probleme.

- **Schwachstellenanalyse**

| **ID** | **Schwachstelle** | **Ursache** | **Auswirkung** |
|--------|-------------------|-------------|----------------|
| S01    |                   |             |                |
| S02    |                   |             |                |

- **Stakeholderanalyse: Interesse und Erwartung**

|     |     |     |
|-----|-----|-----|
|     |     |     |
|     |     |     |

- **Funktionale Anforderungen**

| **ID** | **Anforderung**     | **Priorität** |
|--------|---------------------|---------------|
| FA01   | Das System muss ... | Must          |
| FA02   | Das System soll ... | Should        |

> **Priorisierung:**

| **Priorität** | **Bedeutung**                                    |
|---------------|--------------------------------------------------|
| Must          | Zwingend erforderlich                            |
| Should        | Wichtig, aber nicht zwingend erforderlich        |
| Could         | Wünschenswerte Erweiterung                       |
| Won't         | Nicht Bestandteil der aktuellen Projektumsetzung |
|               |                                                  |

- **TN 3 – Nichtfunktionale Anforderungen und Projektziele**

| **ID** | **Kategorie** | **Anforderung** | **Abnahmekriterium** |
|--------|---------------|-----------------|----------------------|
| NFA01  |               |                 |                      |
| NFA02  |               |                 |                      |

<table>
<colgroup>
<col style="width: 98%" />
<col style="width: 1%" />
</colgroup>
<thead>
<tr class="header">
<th><ul>
<li><p><strong>Projektabgrenzung:</strong> Bestandteil und Nicht-Bestandteile des Projekts</p></li>
</ul></th>
<th></th>
</tr>
</thead>
<tbody>
<tr class="odd">
<td></td>
<td></td>
</tr>
<tr class="even">
<td></td>
<td></td>
</tr>
</tbody>
</table>

- **Messbare Projektziele**

| **ID** | **Kennzahl** | **Zielwert** | **Messverfahren** |
|--------|--------------|--------------|-------------------|
| Z01    |              |              |                   |
| Z02    |              |              |                   |

### Phase 2: Ist- und Sollprozessmodellierung mit BPMN

**Aufgabenstellung**

Auf Grundlage des Lastenhefts den Auftragsbearbeitungsprozess analysieren und ein KI-gestützter Sollprozess entwickeln:

| **Nr.** | **TN** | **Aufgabe**                                         | **Ergebnis**                |
|---------|--------|-----------------------------------------------------|-----------------------------|
| 2.1     | TN 1   | Bestehenden Auftragsbearbeitungsprozess modellieren | BPMN-Istprozess             |
| 2.2     | TN 1   | Schwachstellen im Istprozess kennzeichnen           | Kommentiertes Prozessmodell |
| 2.3     | TN 2   | KI-gestützten Sollprozess modellieren               | BPMN-Sollprozess            |
| 2.4     | TN 2   | Ist- und Sollprozess vergleichen                    | Vergleichstabelle           |

**Vorgaben**

- Verwendung von BPMN 2.0 und Camunda Modeler.

- Darstellung der beteiligten Rollen und Systeme.

- Verwendung geeigneter Tasks, Gateways sowie Start- und Endereignisse.

- Berücksichtigung von Standardfällen und Ausnahmefällen.

- Kennzeichnung manueller und automatisierter Tätigkeiten.

**Abgabedateien auf GitHub:**

docs/

├── as-is-process.bpmn

├── to-be-process.bpmn

└── process-comparison.md

### Phase 3: Systemarchitektur und Datenmodell

**Aufgabenstellung**

Die technische Architektur des Systems und das relationale Datenmodell auf Grundlage des Lastenhefts und des BPMN-Sollprozesses entwickeln:

| **Nr.** | **TN** | **Aufgabe**                                    | **Erwartetes Ergebnis** |
|---------|--------|------------------------------------------------|-------------------------|
| 3.1     | TN 1   | Systemkomponenten identifizieren               | Komponentenübersicht    |
| 3.2     | TN 1   | Systemarchitektur entwerfen                    | Architekturdiagramm     |
| 3.3     | TN 1   | Datenaustausch zwischen Komponenten definieren | Schnittstellenübersicht |
| 3.4     | TN 3   | Entitäten und Attribute identifizieren         | Datenmodell             |
| 3.5     | TN 3   | Beziehungen und Kardinalitäten definieren      | ER-Diagramm             |
| 3.6     | TN 3   | Relationales Datenbankschema erstellen         | SQL-Skript              |

**Vorgaben**

- Verwendung der Technologien aus der Projektdefinition.

- Modularer Aufbau der Anwendung.

- Trennung von Datenimport, KI-Verarbeitung, Validierung und ERP-Integration.

- Relationales Datenmodell in der dritten Normalform.

- Verwendung von Primär- und Fremdschlüsseln.

- SQLite als Datenbank.

**Abgabedateien auf GitHub:**

docs/

├── architecture.md

├── architecture.png

├── interfaces.md

└── data-model.png

data/

└── schema.sql

### Phase 4: Erstellung und Aufbereitung der Testdaten

**Aufgabenstellung**

Realitätsnahe Stammdaten, historische Auftragsdaten und Bestelldokumente werden benötigt.

Als Ausgangspunkt der reale Datensatz [Online Retail II – UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/502/online+retail+ii?utm_source=chatgpt.com).

(oder andere?)

Der Datensatz wird durch synthetische Kundeninformationen, Bestelldokumente und gezielt eingebaute Datenqualitätsprobleme ergänzt.

| **Nr.** | **TN** | **Aufgabe**                              | **Erwartetes Ergebnis**          |
|---------|--------|------------------------------------------|----------------------------------|
| 4.1     | TN 1   | Ausgangsdatensatz analysieren            | Datensatzbeschreibung            |
| 4.2     | TN 1   | Kunden- und Produktstammdaten erstellen  | Zwei CSV-Dateien                 |
| 4.3     | TN 1   | Historische Auftragsdaten aufbereiten    | Historische Bestellungen         |
| 4.4     | TN 2   | Synthetische Bestelldokumente erzeugen   | E-Mail-, PDF- und Excel-Dateien  |
| 4.5     | TN 3   | Fehlerfälle und Referenzdaten definieren | Testfallkatalog und Ground Truth |
| 4.6     | TN 3   | Datenquellen und Lizenzen dokumentieren  | Datendokumentation               |

**Vorgaben**

Für den Prototyp werden folgende Datenmengen vorgesehen:

| **Datenbestand**               | **Anzahl** |
|--------------------------------|------------|
| Produktstammdaten              | 100        |
| Kundenstammdaten               | 50         |
| Historische Bestellungen       | 500        |
| E-Mail-Bestellungen            | 20         |
| PDF-Bestellungen               | 20         |
| Excel-Bestellungen             | 20         |
| **Bestelldokumente insgesamt** | **60**     |

Die Bestelldokumente sollen fehlerfreie und fehlerhafte Bestellungen enthalten. Die Erzeugung möglichst automatisiert mit Python.

**Abgabedateien auf GitHub:**

data/

├── master/

│ ├── customers.csv

│ └── products.csv

├── historical/

│ └── orders.csv

├── incoming/

│ ├── email/

│ ├── pdf/

│ └── excel/

└── ground_truth/

└── expected_results.json

src/

├── prepare_data.py

└── generate_test_data.py

docs/

├── dataset-description.md

└── test-cases.md

### Phase 5: Datenimport und Datenextraktion

**Aufgabenstellung**

Die in Phase 4 erstellten Bestelldokumente sollen automatisch eingelesen und in ein einheitliches Zwischenformat überführt werden. Noch keine KI-gestützte Interpretation der Bestellinformationen. Diese wird in Phase 6 implementiert.

| **Nr.** | **TN** | **Aufgabe**                            | **Erwartetes Ergebnis**          |
|---------|--------|----------------------------------------|----------------------------------|
| 5.1     | TN 1   | E-Mail-Import implementieren           | Python-Modul                     |
| 5.2     | TN 1   | PDF-Import implementieren              | Python-Modul                     |
| 5.3     | TN 1   | Excel-Import implementieren            | Python-Modul                     |
| 5.4     | TN 1   | Zentrale Importfunktion implementieren | Einheitliche Importschnittstelle |
| 5.5     | TN 2   | JSON-Zwischenformat definieren         | Schnittstellenspezifikation      |
| 5.6     | TN 2   | Importfunktionen testen                | Pytest-Testfälle                 |

**Vorgaben**

- Automatische Erkennung des Dateiformats.

- Unterstützung von EML, TXT, PDF und XLSX.

- Extraktion des lesbaren Dokumenteninhalts.

- Einheitliches JSON-Zwischenformat.

- Speicherung von Quelldatei und Dateityp.

- Kontrollierte Behandlung nicht unterstützter oder beschädigter Dateien.

- Keine Interpretation, Korrektur oder Ergänzung von Bestellinformationen.

**Abgabedateien auf GitHub:**

src/

├── \_\_init\_\_.py

└── data_import.py

tests/

└── test_data_import.py

docs/

└── import-interface.md

requirements.txt

### Phase 6: LLM Integration

**Aufgabenstellung**

Die in Phase 5 extrahierten Dokumenteninhalte sollen mithilfe eines Large Language Models (LLM) interpretiert und in strukturierte Bestelldaten im JSON-Format überführt werden.

| **Nr.** | **TN** | **Aufgabe**                                      | **Erwartetes Ergebnis**                                              |
|---------|--------|--------------------------------------------------|----------------------------------------------------------------------|
| 6.1     | TN 2   | Geeignetes LLM auswählen und einrichten          | Funktionsfähiges LLM (z.B. Qwen 2.5 7B, Rechnerausstattung beachten) |
| 6.2     | TN 2   | Prompt für die Informationsextraktion entwickeln | Prompt-Vorlage                                                       |
| 6.3     | TN 2   | LLM-Schnittstelle in Python implementieren       | Python-Modul                                                         |
| 6.4     | TN 2   | JSON-Ausgabe implementieren                      | Strukturierte Bestelldaten                                           |
| 6.5     | TN 3   | LLM-Ausgaben auf strukturelle Korrektheit prüfen | JSON-Schema und Validierungsfunktion                                 |
| 6.6     | TN 3   | LLM-Integration testen                           | Testfälle und Testergebnisse                                         |

**Vorgaben**

- Verwendung eines bereits trainierten Sprachmodells.

- Kostenlose lokale Ausführung mittels Ollama (eine kostenlose Software zur lokalen Ausführung trainierter LLMs auf dem eigenen Computer [ollama.com/download](https://ollama.com/download?utm_source=chatgpt.com)).

- Recherche geeigneter Modelle, beispielsweise über Hugging Face.

- Extraktion von Kundenname, Lieferdatum, Lieferort, Artikeln und Mengen.

- Ausgabe ausschließlich im definierten JSON-Format.

**Abgabedateien auf GitHub**

src/

├── llm_extraction.py

└── schema_validation.py

prompts/

└── order_extraction.txt

schemas/

└── order_schema.json

tests/

└── test_llm_extraction.py

docs/

└── llm-integration.md

### Phase 7: Datenbereinigung und Datenvalidierung

**Aufgabenstellung**

Die in Phase 6 extrahierten JSON-Daten sollen bereinigt, standardisiert, mit den Stammdaten abgeglichen und anhand definierter Geschäftsregeln validiert werden.

| **Technologie (Vorschlag)**          | **Einsatzbereich**                                       |
|--------------------------------------|----------------------------------------------------------|
| Python                               | Bereinigungs- und Validierungslogik                      |
| Pandas                               | Verarbeitung der Stammdaten                              |
| SQLite / SQL                         | Stammdatenabgleich und Dublettenprüfung                  |
| RapidFuzz                            | Erkennung von Schreibfehlern und ähnlichen Bezeichnungen |
| Hugging Face / Sentence Transformers | Semantische Ähnlichkeit von Produktbezeichnungen         |
| Pytest                               | Automatisierte Tests                                     |

| **Nr.** | **TN** | **Aufgabe**                                                        |
|---------|--------|--------------------------------------------------------------------|
| 7.1     | TN 1   | Datenbereinigung und Standardisierung implementieren               |
| 7.2     | TN 1   | Kundenstammdatenabgleich implementieren                            |
| 7.3     | TN 2   | Artikelstammdatenabgleich implementieren                           |
| 7.4     | TN 2   | Fuzzy Matching mit RapidFuzz implementieren                        |
| 7.5     | TN 2   | Semantisches Matching mit einem Hugging-Face-Modell implementieren |
| 7.6     | TN 3   | Geschäftsregeln und fachliche Validierung implementieren           |
| 7.7     | TN 3   | Fehlerprotokollierung und Statuszuweisung implementieren           |
| 7.8     | TN 3   | Validierungsprozess testen                                         |

**Vorgaben**

- Fehlende Informationen erkennen.

- Schreibweisen und Formatierungen vereinheitlichen.

- Kunden anhand von Namen und gegebenenfalls E-Mail-Adressen identifizieren.

- Produkte eindeutig den Artikelstammdaten zuordnen.

- Schreibfehler und alternative Produktbezeichnungen erkennen.

- Preise aus den Artikelstammdaten übernehmen.

- Bestellmengen und Liefertermine überprüfen.

- Doppelte Bestellungen und Änderungsbestellungen erkennen.

- Nicht eindeutig lösbare Fälle zur manuellen Bearbeitung weiterleiten.

- Sämtliche Bereinigungen und Validierungsfehler dokumentieren.

**Abgabedateien auf GitHub**

src/

├── data_cleaning.py

├── customer_matching.py

├── product_matching.py

└── order_validation.py

tests/

└── test_order_validation.py

docs/

└── data-validation.md
