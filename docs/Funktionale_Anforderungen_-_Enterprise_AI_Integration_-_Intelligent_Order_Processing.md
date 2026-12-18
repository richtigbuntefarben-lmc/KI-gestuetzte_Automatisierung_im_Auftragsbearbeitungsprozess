# Funktionale Anforderungen

**Enterprise AI Integration – Intelligent Order Processing**

Priorisierung nach MoSCoW: Must · Should · Could · Won't do

## Workstream A - Import der Bestellungen

| ID | Anforderung | Beschreibung | Priorität | Hinweis |
|---|---|---|---|---|
| FA-01 | E-Mail-Import | Das System liest E-Mails ein und übernimmt Absender, Betreff, Datum und Text. | Must |  |
| FA-02 | PDF-Import | Das System liest PDF-Bestellungen ein und extrahiert ihren Text. | Must |  |
| FA-03 | Excel-Import | Das System liest Bestellungen aus Excel-Dateien ein. | Must |  |
| FA-03A | TXT-Import | Das System liest Bestellungen aus TXT-Dateien ein und übernimmt ihren Text. | Must |  |
| FA-04 | Einheitliche Weiterverarbeitung | Bestellungen aus allen Quellen werden unabhängig vom Eingangsformat einheitlich weiterverarbeitet. Das Originaldokument bleibt erhalten. | Must |  |
| FA-05 | Fehler beim Import | Nicht lesbare oder nicht unterstützte Dateien werden erkannt und gemeldet. | Must |  |
| FA-06 | OCR für gescannte PDFs | Auch Bild-PDFs ohne Textebene können gelesen werden. | Won't do | für Scope-Abgrenzung |

## Workstream B - KI-gestützte Extraktion (LLM)

| ID | Anforderung | Beschreibung | Priorität | Hinweis |
|---|---|---|---|---|
| FA-07 | Datenextraktion | Das System erkennt im Bestelltext automatisch Kunde, Lieferdatum, Lieferort und Positionen (Produkt, Menge, Einheit). | Must |  |
| FA-08 | Strukturierte Ausgabe | Die erkannten Daten liegen in einer festen Struktur vor. Das System prüft, ob die Struktur vollständig und korrekt ist. | Must |  |
| FA-09 | Keine erfundenen Daten | Fehlende Informationen werden als „nicht angegeben“ markiert und nicht ergänzt. | Must |  |
| TA-01 | Quellenangabe je Wert | Zu jedem extrahierten Wert wird die Textstelle bzw. eine Konfidenz gespeichert. |  | für FA-30 |

## Workstream C - Datenbereinigung und Standardisierung

| ID | Anforderung | Beschreibung | Priorität | Hinweis |
|---|---|---|---|---|
| FA-10 | Datumsformat | Datumsangaben werden in ein einheitliches Format gebracht, z.B. 2026-12-15. | Must |  |
| FA-11 | Mengen und Einheiten | Mengen werden als Zahlwert erfasst, Einheiten vereinheitlicht (z. B. „Packung“, „Stück“). | Must |  |
| FA-12 | Produktbezeichnungen | Schreibweisen werden vereinheitlicht und gesondert erfasst, z.B. Merkmale wie Farbe oder Format. | Must |  |
| FA-13 | Tippfehlertoleranz | Offensichtliche Rechtschreibfehler in Produktbezeichnungen werden korrigiert (z. B. „Kopierpaper“ → „Kopierpapier“). Die Originalschreibweise bleibt erhalten. | Should | FA-18 |
| FA-14 | Orts- und Adressangaben | Lieferorte werden einheitlich geschrieben. | Should |  |

## Workstream D - Abgleich mit Stammdaten

| ID | Anforderung | Beschreibung | Priorität | Hinweis |
|---|---|---|---|---|
| FA-15 | Kundenabgleich | Der Kunde wird über Name und/oder E-Mail-Domain in den Stammdaten gesucht. Bei einem Treffer wird die Kunden-ID zugeordnet. | Must |  |
| FA-16 | Bestätigung des Firmennamens | Der Firmenname gilt erst nach dem Abgleich mit den Stammdaten als bestätigt. | Must |  |
| FA-17 | Lieferort prüfen | Der Lieferort wird mit den hinterlegten Niederlassungen des Kunden abgeglichen. | Should |  |
| FA-18 | Artikelabgleich | Produkte werden den Artikeln aus den Stammdaten zugeordnet, auch bei abweichender Schreibweise. Dann wird die Artikelnummer zugeordnet. | Must | FA-13 |
| FA-19 | Mehrdeutige Treffer | Passen mehrere Artikel, zeigt das System die Kandidaten an. Die Position wird nicht automatisch zugeordnet. | Must |  |
| FA-20 | Preisübernahme | Fehlende Preise werden aus den Stammdaten übernommen. | Must |  |

## Workstream E - Validierung und Fehlererkennung

| ID | Anforderung | Beschreibung | Priorität | Hinweis |
|---|---|---|---|---|
| FA-21 | Pflichtfeldprüfung | Das System prüft, ob Kunde, Lieferdatum und mindestens eine Position vorhanden sind. | Must |  |
| FA-22 | Mengenplausibilitätsprüfung | Mengen müssen größer als 0 sein. Unplausible Mengen (z. B. 0, negativ, ungewöhnlich hoch) führen zur manuellen Klärung. | Must |  |
| FA-23 | Datumsplausibilität mit Klärung | Das Lieferdatum darf nicht in der Vergangenheit liegen und muss gültig sein. Unplausible oder unklare Angaben (z. B. zu kurzfristig, „nächste Woche“) führen zur manuellen Klärung. | Must |  |
| FA-24 | Duplikatserkennung | Das System prüft, ob dieselbe Bestellung bereits erfasst wurde. | Must |  |
| FA-25 | Ergänzungen/ Änderungen | Das System erkennt, wenn sich eine Bestellung auf eine bestehende Bestellung bezieht, und gibt sie zur Klärung weiter. | Must |  |
| FA-26 | Widersprüche erkennen | Das System erkennt widersprüchliche Angaben, z. B. wenn Absender und Kunde nicht zusammenpassen oder Positionen doppelt vorkommen. | Must |  |
| FA-27 | Prüfprotokoll | Zu jeder Bestellung wird ein Protokoll mit Prüfung, Ergebnis und Maßnahme erstellt. | Must |  |
| FA-28 | Statusvergabe | Jede Bestellung erhält einen Status: automatisch freigegeben, manuelle Prüfung oder abgelehnt. | Must |  |

## Workstream F - Manuelle Prüfung (Ausnahmefälle)

| ID | Anforderung | Beschreibung | Priorität | Hinweis |
|---|---|---|---|---|
| FA-29 | Arbeitsliste | Mitarbeitende sehen eine Liste aller offenen Ausnahmefälle. | Must |  |
| FA-30 | Prüfansicht | Originaldokument, extrahierte Daten und markierte Probleme werden nebeneinander angezeigt. Zu jedem extrahierten Wert ist erkennbar, aus welcher Textstelle des Originals er stammt. | Must |  |
| FA-31 | Korrigieren und Entscheiden | Mitarbeitende können Werte korrigieren, einen Artikel aus der Kandidatenliste wählen und die Bestellung freigeben oder ablehnen. | Must |  |
| FA-32 | Änderungshistorie | Manuelle Änderungen werden protokolliert: wer, wann, was. | Should |  |

## Workstream G - Übergabe an das ERP-System

| ID | Anforderung | Beschreibung | Priorität | Hinweis |
|---|---|---|---|---|
| FA-33 | Simuliertes ERP | Das simulierte ERP nimmt Bestellungen entgegen, vergibt eine Auftragsnummer und meldet sie zurück. | Must |  |
| FA-34 | Übertragung | Nur freigegebene Bestellungen werden (als JSON) an das ERP übertragen. | Must |  |
| FA-35 | Rückmeldung verarbeiten | Die Auftragsnummer aus dem ERP wird gespeichert. Bei Fehlern wird der Status entsprechend gesetzt. | Must |  |
| FA-36 | Keine Doppelbuchungen | Eine Bestellung kann nicht mehrfach übertragen werden. | Should |  |
| FA-37 | Wiederholung bei Fehlern | Fehlgeschlagene Übertragungen können erneut ausgeführt werden. | Could |  |

## Workstream H - Kennzahlen und Visualisierung

| ID | Anforderung | Beschreibung | Priorität | Hinweis |
|---|---|---|---|---|
| FA-38 | Prozesskennzahlen | Erfasst werden die Anzahl der Bestellungen je Kanal, die Durchlaufzeit und die Automatisierungsquote (ohne manuellen Eingriff). | Must |  |
| FA-39 | Qualitätskennzahlen | Erfasst werden die Ausnahmequote, die Fehlerarten, der Anteil manuell korrigierter Felder und die Trefferquote beim Stammdatenabgleich. | Must |  |
| FA-40 | Dashboard | Das Dashboard zeigt die Anzahl der Bestellungen, automatisch verarbeitete Bestellungen, Bestellungen in manueller Prüfung/Klärung, den Automatisierungsgrad und die Datenbereinigungen, grafisch und mit Zeitverlauf. | Must |  |
| FA-41 | Bestellübersicht | Eine Tabelle zeigt alle Bestellungen mit Auftrag, Kunde und aktuellem Status. | Should |  |

## Workstream I - Automatisierung

| ID | Anforderung | Beschreibung | Priorität | Hinweis |
|---|---|---|---|---|
| FA-42 | Automatischer Prozessablauf | Eingehende Bestellungen lösen die Verarbeitung automatisch aus. Alle Schritte laufen ohne manuellen Start nacheinander ab. | Must |  |
