"""
Analyse des Ausgangsdatensatzes UCI Online Retail II (Phase 4, Aufgabe 4.1).

Liest die Originaldatei, ermittelt Kennzahlen und Datenqualitätsprobleme
und gibt das Ergebnis als Markdown-Tabellen aus. Die Ausgabe wird in
docs/dataset-description.md (Abschnitt 4) übernommen.

Aufruf (im Projektordner):
    python src/analyze_dataset.py
    python src/analyze_dataset.py --file data/raw/online_retail_II.xlsx --out docs/dataset-statistics.md

Voraussetzungen: pandas, openpyxl
"""

import argparse
import re
from pathlib import Path

import pandas as pd

DEFAULT_FILE = Path("data/raw/online_retail_II.xlsx")

# Spaltennamen in der Excel-Datei
COLS = ["Invoice", "StockCode", "Description", "Quantity",
        "InvoiceDate", "Price", "Customer ID", "Country"]

# Artikelcodes laut UCI: 5 Ziffern, in der Praxis oft mit Buchstabenzusatz (z. B. 79323P)
PRODUCT_CODE = re.compile(r"^\d{5}[A-Za-z]{0,2}$")


def load(path: Path) -> pd.DataFrame:
    """Liest alle Tabellenblätter der Datei und fügt sie zusammen."""
    sheets = pd.read_excel(path, sheet_name=None, dtype={"Invoice": str, "StockCode": str})
    frames = []
    for name, df in sheets.items():
        df = df.copy()
        df["Sheet"] = name
        frames.append(df)
    data = pd.concat(frames, ignore_index=True)
    missing = [c for c in COLS if c not in data.columns]
    if missing:
        raise ValueError(f"Spalten fehlen in der Datei: {missing}")
    return data


def de(x, digits: int = 0) -> str:
    """Zahl im deutschen Format: 1.234.567,89"""
    s = f"{x:,.{digits}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def pct(part: int, total: int) -> str:
    return f"{de(part / total * 100, 1)} %" if total else "–"


def analyse(df: pd.DataFrame) -> dict:
    n = len(df)
    invoice = df["Invoice"].astype(str)
    code = df["StockCode"].astype(str).str.strip()

    is_cancel = invoice.str.upper().str.startswith("C")
    is_product = code.str.match(PRODUCT_CODE)
    valid_sale = (~is_cancel) & is_product & (df["Quantity"] > 0) & (df["Price"] > 0)

    r = {}
    # 1. Umfang
    r["Tabellenblätter"] = ", ".join(df["Sheet"].unique())
    r["Zeilen (Bestellpositionen)"] = de(n)
    r["Rechnungen"] = de(invoice.nunique())
    r["Artikelcodes"] = de(code.nunique())
    r["Kunden (mit Customer ID)"] = de(df["Customer ID"].nunique())
    r["Länder"] = de(df["Country"].nunique())
    r["Zeitraum"] = f"{df['InvoiceDate'].min():%d.%m.%Y} – {df['InvoiceDate'].max():%d.%m.%Y}"

    # 2. Datenqualität
    q = {}
    q["Fehlende Customer ID"] = df["Customer ID"].isna().sum()
    q["Fehlende Description"] = df["Description"].isna().sum()
    q["Stornos (Invoice beginnt mit C)"] = is_cancel.sum()
    q["Menge ≤ 0"] = (df["Quantity"] <= 0).sum()
    q["Preis = 0"] = (df["Price"] == 0).sum()
    q["Preis < 0"] = (df["Price"] < 0).sum()
    q["Exakte Duplikate (ganze Zeile)"] = df.duplicated(subset=COLS).sum()
    q["Artikelcode kein Produktcode (z. B. Porto, Gebühren)"] = (~is_product).sum()
    q["Verkaufspositionen (kein Storno, Produktcode, Menge > 0, Preis > 0)"] = valid_sale.sum()

    # 3. Weitere Auffälligkeiten
    desc_per_code = (df.dropna(subset=["Description"])
                       .groupby(code)["Description"].nunique())
    extra = {}
    extra["Artikelcodes mit mehreren Beschreibungen"] = de((desc_per_code > 1).sum())
    extra["Häufigste Nicht-Produktcodes"] = ", ".join(code[~is_product].value_counts().head(8).index)
    extra["Positionen mit rein 5-stelligem Artikelcode"] = pct(code.str.fullmatch(r"\d{5}").sum(), n)
    extra["Rechnungen mit Präfix A (Buchungskorrekturen)"] = de(invoice[invoice.str.upper().str.startswith("A")].nunique())
    extra["Beschreibungen mit Leerzeichen am Anfang/Ende"] = de((df["Description"].dropna() != df["Description"].dropna().str.strip()).sum())
    extra["Anteil Zeilen aus United Kingdom"] = pct((df["Country"] == "United Kingdom").sum(), n)
    sale = df[valid_sale]
    extra["Menge je Position (Median / 99 %-Quantil / Max)"] = (
        f"{de(sale['Quantity'].median())} / {de(sale['Quantity'].quantile(0.99))} / {de(sale['Quantity'].max())}")
    extra["Preis je Einheit in GBP (Median / Max)"] = (
        f"{de(sale['Price'].median(), 2)} / {de(sale['Price'].max(), 2)}")
    per_invoice = sale.groupby("Invoice").size()
    extra["Positionen je Rechnung (Median / Max)"] = f"{de(per_invoice.median())} / {de(per_invoice.max())}"

    return {"umfang": r, "qualitaet": q, "extra": extra, "n": n}


def to_markdown(res: dict) -> str:
    n = res["n"]
    lines = ["### Umfang", "", "| Kennzahl | Wert |", "|---|---|"]
    lines += [f"| {k} | {v} |" for k, v in res["umfang"].items()]
    lines += ["", "### Datenqualität", "", "| Prüfung | Zeilen | Anteil |", "|---|---|---|"]
    lines += [f"| {k} | {de(v)} | {pct(v, n)} |" for k, v in res["qualitaet"].items()]
    lines += ["", "### Weitere Auffälligkeiten", "", "| Merkmal | Wert |", "|---|---|"]
    lines += [f"| {k} | {v} |" for k, v in res["extra"].items()]
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyse UCI Online Retail II")
    parser.add_argument("--file", type=Path, default=DEFAULT_FILE)
    parser.add_argument("--out", type=Path, default=None,
                        help="Ergebnis zusätzlich als Markdown-Datei speichern")
    args = parser.parse_args()

    if not args.file.exists():
        raise SystemExit(f"Datei nicht gefunden: {args.file}\n"
                         "Bitte von https://archive.ics.uci.edu/dataset/502/online+retail+ii "
                         "herunterladen und in data/raw/ ablegen.")

    md = to_markdown(analyse(load(args.file)))
    print(md)
    if args.out:
        args.out.write_text(md, encoding="utf-8")
        print(f"Gespeichert: {args.out}")


if __name__ == "__main__":
    main()
