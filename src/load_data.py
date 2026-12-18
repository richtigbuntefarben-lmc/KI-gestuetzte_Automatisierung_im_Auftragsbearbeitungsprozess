"""Load master data and historical orders into the MySQL databases.

Reads the CSV files in data/master_data and data/historical and writes them
into the two databases created by data/schema.sql:

    order_processing   customer, postal_area, customer_branch, article
    erp_simulation     erp_order, erp_order_item (500 historical orders)

The connection details are read from the file .env in the project folder
(never committed to Git):

    MYSQL_HOST=localhost
    MYSQL_PORT=3306
    MYSQL_USER=iop
    MYSQL_PASSWORD=...

Run from the project folder, after data/schema.sql:

    python src/load_data.py

The script can be run again: it first empties the tables it fills. It stops
if orders have already been processed, so that no order loses its customer.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
MASTER = ROOT / "data" / "master_data"
HISTORICAL = ROOT / "data" / "historical" / "orders.csv"
ENV_FILE = ROOT / ".env"

# Table -> columns, in the order they are inserted.
# Children come after their parents (foreign keys).
TABLES = {
    "order_processing.customer":
        ["customer_id", "name", "email_domain", "country", "active"],
    "order_processing.postal_area":
        ["postal_area_id", "country", "postal_code", "city"],
    "order_processing.customer_branch":
        ["branch_id", "customer_id", "name", "street", "house_number", "postal_area_id"],
    "order_processing.article":
        ["article_id", "article_number", "name", "category", "color", "format",
         "unit", "unit_price", "active"],
    "erp_simulation.erp_order":
        ["erp_order_number", "source_order_id", "customer_id", "branch_id",
         "delivery_date", "received_at"],
    "erp_simulation.erp_order_item":
        ["erp_order_number", "position", "article_number", "quantity", "unit", "unit_price"],
}

# Emptied before loading, children first. article_alias depends on article.
CLEAR_ORDER = [
    "erp_simulation.erp_order_item",
    "erp_simulation.erp_order",
    "order_processing.article_alias",
    "order_processing.article",
    "order_processing.customer_branch",
    "order_processing.postal_area",
    "order_processing.customer",
]

# Codes and numbers that must stay text (leading zeros, letters, postcodes).
TEXT_COLUMNS = {
    "customer_id": str, "article_number": str, "postal_code": str,
    "house_number": str, "order_number": str,
}


# --------------------------------------------------------------------------
# Reading the CSV files
# --------------------------------------------------------------------------

def read_csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, dtype=TEXT_COLUMNS, keep_default_na=True, encoding="utf-8")


def build_rows() -> dict[str, list[tuple]]:
    """All rows to insert, per table. Pure data, no database needed."""
    customers = read_csv(MASTER / "customers.csv")
    postal_areas = read_csv(MASTER / "postal_areas.csv")
    branches = read_csv(MASTER / "customer_branches.csv")
    articles = read_csv(MASTER / "products.csv")
    history = read_csv(HISTORICAL)

    # Fixed article_id 1..100 in file order, so ids stay the same on every load.
    articles.insert(0, "article_id", range(1, len(articles) + 1))

    # The CSV has one line per position; the ERP keeps order head and
    # positions in two tables (3rd normal form).
    heads = (
        history.groupby("order_number", sort=True)
        .agg(customer_id=("customer_id", "first"),
             branch_id=("branch_id", "first"),
             delivery_date=("delivery_date", "first"),
             received_at=("order_date", "first"))
        .reset_index()
        .rename(columns={"order_number": "erp_order_number"})
    )
    heads["source_order_id"] = None  # historical orders did not come through the prototype
    heads["received_at"] = pd.to_datetime(heads["received_at"]).dt.strftime("%Y-%m-%d %H:%M:%S")

    items = history.rename(columns={"order_number": "erp_order_number"})

    frames = {
        "order_processing.customer": customers,
        "order_processing.postal_area": postal_areas,
        "order_processing.customer_branch": branches,
        "order_processing.article": articles,
        "erp_simulation.erp_order": heads,
        "erp_simulation.erp_order_item": items,
    }
    return {table: _to_rows(frames[table], columns) for table, columns in TABLES.items()}


def _to_rows(frame: pd.DataFrame, columns: list[str]) -> list[tuple]:
    """DataFrame -> list of tuples; empty cells become None (SQL NULL)."""
    subset = frame[columns].astype(object).where(frame[columns].notna(), None)
    return [tuple(_plain(v) for v in row) for row in subset.itertuples(index=False)]


def _plain(value):
    """numpy numbers -> plain Python numbers, so every database driver accepts them."""
    if hasattr(value, "item"):
        return value.item()
    return value


# --------------------------------------------------------------------------
# Writing to the database
# --------------------------------------------------------------------------

def load(connection, rows: dict[str, list[tuple]], placeholder: str = "%s") -> dict[str, int]:
    """Empty the tables and insert all rows in one transaction."""
    cursor = connection.cursor()
    cursor.execute("SELECT COUNT(*) FROM order_processing.orders")
    if cursor.fetchone()[0] > 0:
        raise RuntimeError(
            "In order_processing.orders liegen schon Bestellungen. "
            "Stammdaten werden nicht überschrieben. Zum Neuaufbau zuerst "
            "data/schema.sql ausführen."
        )
    try:
        for table in CLEAR_ORDER:
            cursor.execute(f"DELETE FROM {table}")
        for table, columns in TABLES.items():
            marks = ", ".join([placeholder] * len(columns))
            sql = f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({marks})"
            cursor.executemany(sql, rows[table])
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    counts = {}
    for table in TABLES:
        cursor.execute(f"SELECT COUNT(*) FROM {table}")
        counts[table] = cursor.fetchone()[0]
    return counts


def read_env(path: Path = ENV_FILE) -> dict[str, str]:
    """Read KEY=VALUE lines from .env (comments and empty lines are skipped)."""
    if not path.exists():
        raise FileNotFoundError(
            f"{path.name} fehlt. Lege die Datei im Projektordner an "
            "(Vorlage: .env.example)."
        )
    settings = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            settings[key.strip()] = value.strip().strip('"').strip("'")
    return settings


def connect():
    import pymysql  # imported here so the tests can run without MySQL

    env = read_env()
    return pymysql.connect(
        host=env.get("MYSQL_HOST", "localhost"),
        port=int(env.get("MYSQL_PORT", "3306")),
        user=env["MYSQL_USER"],
        password=env["MYSQL_PASSWORD"],
        charset="utf8mb4",
        autocommit=False,
    )


def main() -> int:
    rows = build_rows()
    connection = connect()
    try:
        counts = load(connection, rows)
    except RuntimeError as err:
        print(err)
        return 1
    finally:
        connection.close()
    for table, count in counts.items():
        print(f"{table:<35} {count:>5} Zeilen")
    return 0


if __name__ == "__main__":
    sys.exit(main())
