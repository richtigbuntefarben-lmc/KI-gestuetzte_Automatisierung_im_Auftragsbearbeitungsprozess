# Nichtfunktionale Anforderungen

**Enterprise AI Integration – Intelligent Order Processing**

| ID | Kategorie | Anforderung | Abnahmekriterium |
|---|---|---|---|
| NFA-01 | Performance | Die Anwendung muss Bestellungen innerhalb einer angemessenen Zeit verarbeiten können. | Eine Bestellung wird innerhalb von maximal 10 Sekunden verarbeitet (ohne manuelle Prüfung und externe API-Verzögerungen). |
| NFA-02 | Zuverlässigkeit | Die Anwendung muss auch bei fehlerhaften oder unvollständigen Eingabedaten stabil bleiben. | Fehlerhafte Eingaben führen nicht zum Absturz der Anwendung. Fehler werden protokolliert und nachvollziehbar angezeigt. |
| NFA-03 | Datensicherheit | Sensible Kunden- und Bestelldaten müssen vor unberechtigtem Zugriff geschützt werden. | Zugangsdaten und API-Schlüssel werden nicht im Quellcode gespeichert. Geschützte Bereiche sind nur für berechtigte Benutzer zugänglich. |
| NFA-04 | Benutzerfreundlichkeit | Die Benutzeroberfläche muss intuitiv und verständlich gestaltet sein, damit Mitarbeiter Bestellungen und Ausnahmefälle einfach bearbeiten können. | Ein Mitarbeiter kann ohne zusätzliche technische Anleitung eine Bestellung einsehen, einen Ausnahmefall prüfen und freigeben. |
| NFA-05 | Wartbarkeit | Die Anwendung muss modular aufgebaut sein, damit einzelne Komponenten unabhängig voneinander angepasst und erweitert werden können. | Die Module für Datenimport, KI-Verarbeitung, Datenabgleich und ERP-Übertragung sind logisch voneinander getrennt. |
| NFA-06 | Skalierbarkeit | Die Anwendung muss so konzipiert sein, dass zukünftig zusätzliche Datenquellen und eine größere Anzahl an Bestellungen integriert werden können. | Eine zusätzliche Datenquelle kann integriert werden, ohne die bestehende Kernlogik der Auftragsverarbeitung grundlegend verändern zu müssen. |
| NFA-07 | Nachvollziehbarkeit | Die Verarbeitungsschritte und Entscheidungen der KI müssen nachvollziehbar dokumentiert werden. | Für jede Bestellung können Importzeitpunkt, Verarbeitungsergebnis, erkannte Fehler, manuelle Änderungen und Freigabestatus eingesehen werden. |
| NFA-08 | Interoperabilität | Die Anwendung muss über standardisierte Schnittstellen mit externen Systemen kommunizieren können. | Die ERP-Übertragung erfolgt über eine REST-API unter Verwendung eines dokumentierten Datenformats (z. B. JSON). Fehlerhafte API-Aufrufe werden erkannt und behandelt. |
| NFA-09 | KI-Sicherheit | Die Anwendung muss vor Prompt-Injection-Angriffen geschützt sein. Externe Eingabedaten dürfen die Systemanweisungen des LLM nicht überschreiben oder unberechtigte Aktionen auslösen. | Bei mindestens 20 definierten Prompt-Injection-Testfällen werden keine geschützten Systemanweisungen offengelegt, keine unberechtigten Aktionen ausgeführt und keine Sicherheitsregeln umgangen. |
