"""Tests for src/load_data.py.

They check the rows that would be written, without a database:
numbers, keys and references between the tables.
"""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from load_data import TABLES, build_rows, read_env  # noqa: E402


@pytest.fixture(scope="module")
def rows():
    return build_rows()


def column(rows, table, name):
    index = TABLES[table].index(name)
    return [row[index] for row in rows[table]]


def test_row_counts(rows):
    counts = {table: len(r) for table, r in rows.items()}
    assert counts == {
        "order_processing.customer": 50,
        "order_processing.postal_area": 98,
        "order_processing.customer_branch": 83,
        "order_processing.article": 100,
        "erp_simulation.erp_order": 500,
        "erp_simulation.erp_order_item": 2485,
    }


def test_every_row_matches_its_columns(rows):
    for table, columns in TABLES.items():
        assert all(len(row) == len(columns) for row in rows[table]), table


def test_primary_keys_are_unique(rows):
    for table, key in [
        ("order_processing.customer", "customer_id"),
        ("order_processing.postal_area", "postal_area_id"),
        ("order_processing.customer_branch", "branch_id"),
        ("order_processing.article", "article_id"),
        ("order_processing.article", "article_number"),
        ("erp_simulation.erp_order", "erp_order_number"),
    ]:
        values = column(rows, table, key)
        assert len(values) == len(set(values)), f"{table}.{key}"


def test_items_have_unique_positions_per_order(rows):
    pairs = list(zip(
        column(rows, "erp_simulation.erp_order_item", "erp_order_number"),
        column(rows, "erp_simulation.erp_order_item", "position"),
    ))
    assert len(pairs) == len(set(pairs))


def test_references_point_to_existing_rows(rows):
    customers = set(column(rows, "order_processing.customer", "customer_id"))
    postal_areas = set(column(rows, "order_processing.postal_area", "postal_area_id"))
    branches = set(column(rows, "order_processing.customer_branch", "branch_id"))
    articles = set(column(rows, "order_processing.article", "article_number"))
    orders = set(column(rows, "erp_simulation.erp_order", "erp_order_number"))

    assert set(column(rows, "order_processing.customer_branch", "customer_id")) <= customers
    assert set(column(rows, "order_processing.customer_branch", "postal_area_id")) <= postal_areas
    assert set(column(rows, "erp_simulation.erp_order", "customer_id")) <= customers
    assert set(column(rows, "erp_simulation.erp_order", "branch_id")) <= branches
    assert set(column(rows, "erp_simulation.erp_order_item", "article_number")) <= articles
    assert set(column(rows, "erp_simulation.erp_order_item", "erp_order_number")) == orders


def test_codes_stay_text(rows):
    """Customer numbers, article numbers and postcodes must not turn into numbers."""
    assert all(isinstance(v, str) for v in column(rows, "order_processing.customer", "customer_id"))
    assert all(isinstance(v, str) for v in column(rows, "order_processing.article", "article_number"))
    assert all(isinstance(v, str) for v in column(rows, "order_processing.postal_area", "postal_code"))


def test_historical_orders_have_no_source_order(rows):
    assert set(column(rows, "erp_simulation.erp_order", "source_order_id")) == {None}


def test_quantities_and_prices_are_valid(rows):
    assert all(q > 0 for q in column(rows, "erp_simulation.erp_order_item", "quantity"))
    assert all(p >= 0 for p in column(rows, "order_processing.article", "unit_price"))


def test_read_env(tmp_path):
    env = tmp_path / ".env"
    env.write_text("# comment\nMYSQL_USER=iop\nMYSQL_PASSWORD='geheim'\n\n", encoding="utf-8")
    assert read_env(env) == {"MYSQL_USER": "iop", "MYSQL_PASSWORD": "geheim"}


def test_missing_env_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        read_env(tmp_path / ".env")
