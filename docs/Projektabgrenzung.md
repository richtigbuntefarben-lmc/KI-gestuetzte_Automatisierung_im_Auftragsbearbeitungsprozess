# Projektabgrenzung

## 1. Bestandteile des Projekts (In Scope)

Folgende Funktionen und Aufgaben sind Bestandteil des Projekts:

1.  **Import von Bestellungen:** Import von Bestellungen aus
    unterschiedlichen vorgegebenen Datenquellen und Dateiformaten.
2.  **KI-gestützte Datenextraktion:** Einsatz eines Large Language
    Models (LLM), um relevante Informationen aus Bestellungen zu
    extrahieren.
3.  **Datenbereinigung und Standardisierung:** Vereinheitlichung und
    Aufbereitung der extrahierten Bestelldaten.
4.  **Stammdatenabgleich:** Abgleich der extrahierten Kunden- und
    Produktdaten mit bereitgestellten Stammdaten.
5.  **Fehlererkennung:** Erkennung von fehlenden, fehlerhaften oder
    widersprüchlichen Bestellinformationen.
6.  **Manuelle Prüfung:** Bereitstellung einer Benutzeroberfläche, über
    die Mitarbeiter Ausnahmefälle prüfen, korrigieren und freigeben
    können.
7.  **ERP-Anbindung:** Übertragung freigegebener Bestellungen über eine
    REST-API an ein simuliertes ERP-System.
8.  **Kennzahlenerfassung und Visualisierung:** Erfassung und grafische
    Darstellung von Prozess- und Qualitätskennzahlen, beispielsweise
    Verarbeitungsdauer, Fehlerquote und Automatisierungsgrad.

## 2. Nicht-Bestandteile des Projekts (Out of Scope)

Folgende Funktionen und Aufgaben sind ausdrücklich nicht Bestandteil des
Projekts:

1.  **Anbindung eines produktiven ERP-Systems:** Es erfolgt keine
    Integration in ein tatsächlich eingesetztes ERP-System eines
    Unternehmens. Stattdessen wird ein simuliertes ERP-System verwendet.
2.  **Produktiver Unternehmenseinsatz:** Die Anwendung wird als
    Projektprototyp entwickelt und ist nicht für den unmittelbaren
    Einsatz im laufenden Geschäftsbetrieb vorgesehen.
3.  **Entwicklung eines eigenen LLM:** Es wird kein eigenes
    KI-Sprachmodell trainiert oder von Grund auf entwickelt. Stattdessen
    werden bestehende LLMs über geeignete Schnittstellen eingebunden.
4.  **Automatische Rechnungsstellung:** Die Erstellung, Prüfung und der
    Versand von Rechnungen sind nicht Bestandteil des Projekts.
5.  **Zahlungsabwicklung:** Zahlungsprozesse, Überweisungen und die
    Überwachung von Zahlungseingängen werden nicht umgesetzt.
6.  **Lager- und Versandverwaltung:** Die Verwaltung von Lagerbeständen,
    Kommissionierung und Versandabwicklung ist nicht Bestandteil der
    Anwendung.
7.  **Verwaltung von Kundenkonten:** Eine vollständige Kundenverwaltung
    einschließlich Registrierung, Vertragsverwaltung und
    Kundenkommunikation wird nicht entwickelt.
8.  **Vollständige Automatisierung aller Ausnahmefälle:** Bestellungen
    mit unklaren oder widersprüchlichen Angaben werden nicht
    zwangsläufig automatisch verarbeitet, sondern zur manuellen Prüfung
    weitergeleitet.
