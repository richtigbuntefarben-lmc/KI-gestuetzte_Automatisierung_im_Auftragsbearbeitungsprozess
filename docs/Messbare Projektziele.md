# Messbare Projektziele
Enterprise AI Integration – Intelligent Order Processing

| ID | Kennzahl | Zielwert | Messverfahren |
|---|---|---|---|
| PZ-01 | Erfolgreiche Bestellimporte | Mindestens 95 % der gültigen Testbestellungen werden erfolgreich importiert. | Anzahl erfolgreich importierter Bestellungen im Verhältnis zur Gesamtzahl gültiger Testbestellungen. |
| PZ-02 | Extraktionsgenauigkeit | Mindestens 90 % der relevanten Bestellinformationen werden korrekt durch das LLM extrahiert. | Vergleich der extrahierten Daten mit zuvor definierten Referenzdaten. |
| PZ-03 | Datenvollständigkeit | Mindestens 95 % der Pflichtfelder sind nach der Datenaufbereitung korrekt befüllt. | Automatisierte Überprüfung der Pflichtfelder anhand eines definierten Testdatensatzes. |
| PZ-04 | Stammdatenabgleich | Mindestens 95 % der eindeutig zuordenbaren Kunden- und Produktdaten werden korrekt erkannt. | Vergleich der automatischen Zuordnungen mit den vorhandenen Referenz-Stammdaten. |
| PZ-05 | Fehlererkennung | Mindestens 90 % der absichtlich eingebauten Fehler und Widersprüche werden erkannt. | Test mit einem Datensatz, der gezielt fehlerhafte und widersprüchliche Bestellungen enthält. |
| PZ-06 | Automatisierungsgrad | Mindestens 70 % der fehlerfreien Testbestellungen werden ohne manuelle Nachbearbeitung verarbeitet. | Anteil der vollständig automatisiert verarbeiteten Bestellungen an allen fehlerfreien Testbestellungen (ohne eingebauten Fehler). |
| PZ-07 | ERP-Übertragung | 100 % der freigegebenen und gültigen Testbestellungen werden erfolgreich an das simulierte ERP-System übertragen. | Überprüfung der API-Antworten und des Bestelleingangs im simulierten ERP-System. |
| PZ-08 | Fehlalarme | Höchstens 10 % der gemeldeten Befunde sind unbegründet. | Anzahl der gemeldeten Befunde, die nicht in den Soll-Ergebnissen stehen, im Verhältnis zu allen gemeldeten Befunden. |
