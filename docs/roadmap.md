# Roadmap

Stand: 18.12.2026

## Meilensteine

| Phase | Meilenstein | Ergebnis | Status |
|---|---|---|---|
| 0 | Vorbereitung | Repository, Ordnerstruktur, `README.md`, `.gitignore` | erledigt 07.12.2026 |
| 1 | Anforderungen | funktionale Anforderungen (MoSCoW), User Stories, nichtfunktionale Anforderungen, messbare Projektziele, Projektabgrenzung (`docs/`); TXT-Import als FA-03A und Fehlalarmquote als PZ-08 ergänzt | erledigt 08.12.2026, ergänzt 18.12.2026 |
| 2 | Ist- und Sollprozess | BPMN-Istprozess (`docs/BPMN_Ist-Prozess_Bestellvorgang.svg`), BPMN-Sollprozess (`docs/BPMN_Soll_Prozess_Bestellvorgang.bpmn`, `.png`) | erledigt 09.12.2026, ohne 2.2 |
| 3 | Architektur und Datenmodell | Architektur und Schnittstellen (`docs/architecture.md`, `docs/architecture.png`, `docs/Technologiefluss.drawio`, `docs/interfaces.md`), Datenmodell für MySQL (`docs/data-model.png`, `data/schema.sql`) | erledigt 16.12.2026 |
| 4 | Testdaten | Stammdaten und 500 historische Bestellungen (`data/`), 60 Testbestellungen (`data/inbox/`), Soll-Ergebnisse, `docs/dataset-description.md`, `docs/test_cases.md`, Skripte in `src/` | erledigt 16.12.2026 |
| 5 | Umwandlung in JSON | Skript zum Umwandeln der Dateiformate (E-Mail, PDF, Excel, TXT) in JSON (`src/data_import.py`), Beschreibung des JSON-Formats (`docs/import-interface.md`), Tests, Testkonzept (`docs/test-plan.md`) | erledigt 18.12.2026 |
| – | Datenbank | MySQL eingerichtet und befüllt (`src/load_data.py`), Prüfabfragen (`data/checks.sql`) | erledigt 18.12.2026 |
| 6 | Sprachmodell | Ollama und Qwen 2.5 7B eingerichtet. Erster Test mit Testbestellung E-01: Kunde, Datum, Lieferort und Mengen richtig; Einheit fehlte, Text leicht verändert, kein reines JSON. Daraufhin Prompt (`prompts/order_extraction.txt`), Antwortformat (`schemas/order_schema.json`) und Python-Skript (`src/llm_extraction.py`) erstellt | in Arbeit |
| 7 | Bereinigung und Prüfung | Abgleich mit Stammdaten, Geschäftsregeln, Status | offen |
| 8 | ERP-Simulation | REST-Schnittstelle mit FastAPI | offen |
| 9 | Automatisierung | Workflows mit n8n | offen |
| 10 | Oberfläche und Dashboard | Kennzahlen und Dashboard-Entwurf (`docs/Dashboard_KPIs_Design.md`, `docs/dashboard-mockup.png`); Umsetzung mit Streamlit | in Arbeit |
| 11 | Test und Auswertung | Ergebnisse gegen die Soll-Ergebnisse | offen |
| 12 | Wirtschaftlichkeit und Datenschutz | Analyse | offen |
| 13 | Dokumentation | README auf Englisch (`README.md`): Project Overview bis Technology Stack befüllt; offen sind Installation, Demonstration, Testing and Evaluation, Security and Data Privacy, Project Team and Contributions | in Arbeit |
| 14 | Präsentation | Video (Pitch) | offen |
