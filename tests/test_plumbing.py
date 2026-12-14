"""Unit tests for raw audit and SQLite staging loader plumbing."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd
import pytest

from src.audit import inspect_raw_dir, render_audit_markdown
from src.config import EXPECTED_OLIST_FILES
from src.load_raw import load_raw_to_sqlite


def _write_synthetic_olist_csvs(raw_dir: Path) -> None:
    """Create tiny synthetic Olist CSV fixtures inside a temporary directory."""
    customers = pd.DataFrame(
        [
            {"customer_id": "c1", "customer_unique_id": "u1", "customer_state": "SP"},
            {"customer_id": "c2", "customer_unique_id": "u1", "customer_state": "SP"},
            {"customer_id": "c2", "customer_unique_id": "u1", "customer_state": "SP"},
        ]
    )
    customers.to_csv(raw_dir / "olist_customers_dataset.csv", index=False)

    orders = pd.DataFrame(
        [
            {
                "order_id": "o1",
                "customer_id": "c1",
                "order_status": "delivered",
                "order_purchase_timestamp": "2018-01-10 10:00:00",
            },
            {
                "order_id": "o2",
                "customer_id": "c2",
                "order_status": "canceled",
                "order_purchase_timestamp": None,
            },
            {
                "order_id": "o3",
                "customer_id": "c3",
                "order_status": "delivered",
                "order_purchase_timestamp": "2018-03-15 14:30:00",
            },
        ]
    )
    orders.to_csv(raw_dir / "olist_orders_dataset.csv", index=False)

    items = pd.DataFrame(
        [
            {"order_id": "o1", "order_item_id": 1, "product_id": "p1", "price": 100.0},
            {"order_id": "o2", "order_item_id": 1, "product_id": "p2", "price": 50.0},
            {"order_id": "o3", "order_item_id": 1, "product_id": "p1", "price": 75.0},
        ]
    )
    items.to_csv(raw_dir / "olist_order_items_dataset.csv", index=False)


def test_inspect_raw_dir_empty_reports_all_missing(tmp_path: Path) -> None:
    report = inspect_raw_dir(tmp_path)

    assert report["expected_count"] == len(EXPECTED_OLIST_FILES)
    assert report["present_count"] == 0
    assert len(report["missing_files"]) == len(EXPECTED_OLIST_FILES)
    assert all(not info["exists"] for info in report["tables"].values())


def test_inspect_raw_dir_counts_rows_nulls_duplicates_and_orders(tmp_path: Path) -> None:
    _write_synthetic_olist_csvs(tmp_path)

    report = inspect_raw_dir(tmp_path)

    assert report["present_count"] == 3
    assert len(report["missing_files"]) == len(EXPECTED_OLIST_FILES) - 3

    cust = report["tables"]["stg_customers"]
    assert cust["exists"] is True
    assert cust["row_count"] == 3
    assert cust["duplicate_key_rows"] == 1

    orders = report["tables"]["stg_orders"]
    assert orders["exists"] is True
    assert orders["row_count"] == 3
    assert orders["duplicate_key_rows"] == 0
    assert orders["null_counts"]["order_purchase_timestamp"] == 1
    assert orders["order_status_counts"] == {"delivered": 2, "canceled": 1}
    assert orders["purchase_timestamp_min"] == "2018-01-10 10:00:00"
    assert orders["purchase_timestamp_max"] == "2018-03-15 14:30:00"


def test_render_audit_markdown_includes_summary_and_order_statuses(tmp_path: Path) -> None:
    _write_synthetic_olist_csvs(tmp_path)
    report = inspect_raw_dir(tmp_path)

    markdown = render_audit_markdown(report)

    assert "# Raw Dataset Audit Summary" in markdown
    assert "**Files Found:** 3 / 9" in markdown
    assert "`stg_orders`" in markdown
    assert "`delivered` | 2" in markdown
    assert "`canceled` | 1" in markdown
    assert "`order_purchase_timestamp` (1)" in markdown


def test_load_raw_to_sqlite_loads_tables_and_raises_when_empty(tmp_path: Path) -> None:
    empty_dir = tmp_path / "empty"
    empty_dir.mkdir()
    db_path = tmp_path / "test.db"

    with pytest.raises(FileNotFoundError):
        load_raw_to_sqlite(empty_dir, db_path)

    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    _write_synthetic_olist_csvs(raw_dir)

    counts = load_raw_to_sqlite(raw_dir, db_path)

    assert counts == {
        "stg_customers": 3,
        "stg_orders": 3,
        "stg_order_items": 3,
    }
    assert db_path.is_file()

    conn = sqlite3.connect(db_path)
    try:
        for table_name, expected_rows in counts.items():
            actual_rows = conn.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0]
            assert actual_rows == expected_rows
    finally:
        conn.close()


def test_subfolder_resolution_works_for_nested_dir(tmp_path: Path) -> None:
    nested_dir = tmp_path / "olistbr"
    nested_dir.mkdir()
    _write_synthetic_olist_csvs(nested_dir)

    report = inspect_raw_dir(tmp_path)
    assert report["present_count"] == 3

    db_path = tmp_path / "nested.db"
    counts = load_raw_to_sqlite(tmp_path, db_path)
    assert counts == {
        "stg_customers": 3,
        "stg_orders": 3,
        "stg_order_items": 3,
    }
