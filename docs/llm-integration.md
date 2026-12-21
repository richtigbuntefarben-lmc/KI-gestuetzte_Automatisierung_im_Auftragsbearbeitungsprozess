# Sprachmodell-Integration (Phase 6)

Das Sprachmodell liest aus dem JSON-Zwischenformat Kunde, Liefertermin, Lieferort und Positionen aus. Aufbau siehe `architecture.md` (AE-03 und Modul „KI-Extraktion“). Alle Läufe mit Ollama 0.40.24 und Modell `qwen2.5:7b`.

## Testläufe

| Nr. | Datum | Einstellungen | Umfang | Ergebnis | Maßnahme für den nächsten Lauf |
|---|---|---|---|---|---|
| 1 | 18.12.2026 | Prompt v0 (`prompts/order_extraction_v0.txt`), von Hand im Chat, Standard-Temperatur | E-01 | Kunde, Liefertermin, Lieferort und Mengen richtig. Einheit fehlt, Artikelname verändert („KinderSchürze“), JSON in einen Codeblock eingepackt. | Temperatur 0, damit gleiche Eingaben gleiche Antworten ergeben. Antwortformat fest vorgeben (`schemas/order_schema.json`). Prompt mit Regeln: Einheit immer angeben, Artikelnamen nicht verbessern, nur JSON. Daraus Prompt v1. |
| 2 | 20.12.2026 | Prompt v1, Temperatur 0, Skript `src/llm_extraction.py` | E-01 | Alle Felder richtig, Einheit „Stück“, Artikelnamen wörtlich, reines JSON. Textstelle zu grob (ganze Zeile statt „10“ oder „Stück“). 24 s. | Lauf über alle Bestellungen. Die grobe Textstelle wird mit den Maßnahmen aus Lauf 3 behoben. |
| 3 | 20.12.2026 | wie Lauf 2, ausgewertet mit `src/evaluate_extraction.py` | 57 lesbare Bestellungen | 552 von 598 Feldern richtig (92 %). Kunde 100 %, Liefertermin 98 %, Lieferort 98 %, Anzahl Positionen 95 %, Menge 97 %, Einheit 81 %. Dauer: Median 22 s, höchstens 112 s, gesamt 25,5 Min. | siehe Abweichungen |

## Abweichungen in Lauf 3

| Abweichung | Dokumente | Ursache | Maßnahme |
|---|---|---|---|
| Einheit nicht in Grundform („Packungen“, „Sets“, „pcs“, „pièces“, „lots“) | 34 Positionen, z. B. E-03, P-07, X-08 | Die Regel „Grundform“ wird bei Mehrzahl und fremdsprachigen Einheiten nicht befolgt. | Prompt: Einheit immer in deutscher Einzahl; „pcs“, „pieces“, „pièces“ → Stück, „packs“ → Packung, „lots“ → Set |
| Position erfunden („wie letztes Mal“) | E-09 | Das Modell ergänzt eine Bestellung, die keine Artikel nennt. | Prompt: Positionen nur, wenn ein Artikel im Text genannt ist. Verweise wie „wie letztes Mal“ ergeben eine leere Liste. |
| Doppelte Position zusammengefasst | P-18 | Das Modell fasst gleiche Zeilen zusammen. | Prompt: Jede Zeile ist eine eigene Position, auch wenn sie einer anderen gleicht. Nichts zusammenfassen. |
| Negative Menge weggelassen | P-10 | Das Modell hält −5 für unmöglich. | Prompt: Menge genau übernehmen, auch wenn sie negativ oder 0 ist. |
| „1.000 sets“ als 1000 gelesen | X-18 | In der englischen Bestellung kann „1.000“ 1 oder 1000 bedeuten, das Modell rät. | Prompt: Ist eine Zahl mehrdeutig, ist value null und source_text die Originalschreibweise. |
| Ungültiges Datum „31.02.2027“ als 2027-02-31 übernommen | P-13 | Das Modell prüft nicht, ob es das Datum gibt. | Prompt: Ein Datum, das es nicht gibt, ergibt value null. |
| 23 von 25 Positionen, ab Position 19 verschoben | P-08 | Vermutlich ist der Text länger, als das Modell auf einmal verarbeitet (Kontextlänge). | `src/llm_extraction.py`: Kontextlänge erhöhen, `"num_ctx": 8192` |
| Textstelle umfasst die ganze Zeile | E-01 (Lauf 2), betrifft alle Positionen | Der Prompt sagt nicht, wie genau die Textstelle sein soll. | Prompt: source_text nur die Stelle mit dem Wert, z. B. „10“ statt „- 10 Stück Kinderschürze Fairy Cake pink“ |
| „unsere Filiale in Düsseldorf“ wörtlich übernommen | E-04 | Kein Fehler des Modells. Die Auswertung erkennt den Ort nur an Straße oder Postleitzahl. | `src/evaluate_extraction.py`: Ort auch am Stadtnamen erkennen |
