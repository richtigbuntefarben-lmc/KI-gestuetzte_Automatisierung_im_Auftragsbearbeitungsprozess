# Kennzahlen und Dashboard

Das Dashboard zeigt, wie gut die automatisierte Bestellbearbeitung arbeitet. Berechnet werden die Kennzahlen von Modul 7 aus den Daten in `orders`, `order_item`, `process_event`, `validation_check`, `review_action` und `ground_truth` (siehe `architecture.md`, AE-11 und AE-12).

## Mockup

![Dashboard-Mockup mit Beispielwerten](dashboard-mockup.png)

Die Werte sind frei gewählte Beispiele. Der Zeitraum wird oben eingestellt; alle Kennzahlen beziehen sich auf die Bestellungen, deren Eingangszeit in diesem Zeitraum liegt. Violette Kacheln (Testlauf) lassen sich nur für Testbestellungen mit Soll-Ergebnis berechnen.

## Prozess- und Qualitätskennzahlen

| Art | Kennzahl | Darstellung |
|---|---|---|
| Prozess (FA-38) | Bestellungen gesamt und je Kanal | Kachel, Balken, Zeitverlauf |
| Prozess (FA-38) | automatisch verarbeitet und offen in Prüfung | zwei Kacheln |
| Prozess (FA-38) | Automatisierungsquote: ohne manuellen Eingriff übertragene ÷ alle Bestellungen | Kachel, Zeitverlauf |
| Prozess (FA-38) | Durchlaufzeit Eingang bis ERP, automatisch und manuell (Median) | zwei Kacheln |
| Prozess (FA-38) | eingesparte Arbeitszeit und Kostenersparnis | Kachel |
| Qualität (FA-39) | Ausnahmequote | Kachel |
| Qualität (FA-39) | Fehlerarten | Balken |
| Qualität (FA-39) | manuell korrigierte Felder | Kachel |
| Qualität (FA-39) | Trefferquote Stammdatenabgleich | Kachel |
| Qualität (FA-40) | Datenbereinigungen | Kachel, Zeitverlauf |

## Projektziele

Gemessen an den Testbestellungen und ihren Soll-Ergebnissen. Angezeigt werden Ist-Wert, absolute Zahlen (z. B. „33 von 36“) und Ampel.

| Projektziel | Gemessen an | Ampel |
|---|---|---|
| **PZ-02 Extraktion** | Feldern der 57 lesbaren Testbestellungen | g ≥ 90 %<br>y 85 bis unter 90 %<br>r < 85 % |
| **PZ-04 Stammdatenabgleich** | eindeutig zuordenbaren Kunden, Lieferorten und Artikeln | g ≥ 95 %<br>y 90 bis unter 95 %<br>r < 90 % |
| **PZ-05 Fehlererkennung** | 36 Testbestellungen mit eingebautem Fehler | g ≥ 90 %<br>y 85 bis unter 90 %<br>r < 85 % |
| **PZ-06 Automatisierung** | 24 fehlerfreien Testbestellungen | g ≥ 70 %<br>y 65 bis unter 70 %<br>r < 65 % |
| **PZ-08 Fehlalarme** | allen gemeldeten Befunden | g ≤ 10 %<br>y über 10 bis 15 %<br>r > 15 % |
| PZ-01 Import | 57 lesbaren Testbestellungen | g ≥ 95 %<br>y 90 bis unter 95 %<br>r < 90 % |
| PZ-03 Pflichtfelder | 24 fehlerfreien Testbestellungen | g ≥ 95 %<br>y 90 bis unter 95 %<br>r < 90 % |
| PZ-07 ERP-Übertragung | freigegebenen Bestellungen (`approved`, `auto_approved`) | g 100 %<br>r < 100 % |

Kernziele sind fett. PZ-05 und PZ-08 gehören zusammen: Strengere Prüfungen erkennen mehr Fehler, erzeugen aber mehr Fehlalarme.

## Vorgaben für die Umsetzung

- Jede automatische Korrektur (z. B. Datum umformatiert) wird in `validation_check` mit Schweregrad „info“ gespeichert, damit Datenbereinigungen gezählt werden können.
- `validation_check` verwendet dieselben Fehlercodes wie `expected_results.json`, damit erkannte und erwartete Fehler verglichen werden können.
