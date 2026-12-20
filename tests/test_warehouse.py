"""Unit tests for Phase 2 SQLite star-schema builder and reconciliation."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

from src.build_warehouse import build_star_schema
from src.load_raw import load_raw_to_sqlite
from src.reconcile import render_reconciliation_markdown, run_reconciliation


def _create_full_synthetic_olist_db(tmp_path: Path) -> Path:
    """Create a hand-computed synthetic Olist dataset and load staging tables."""
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()

    pd.DataFrame(
        [
            {
                "customer_id": "c1",
                "customer_unique_id": "u1",
                "customer_zip_code_prefix": "01001",
                "customer_city": "sao paulo",
                "customer_state": "SP",
            },
            {
                "customer_id": "c2",
                "customer_unique_id": "u1",
                "customer_zip_code_prefix": "20010",
                "customer_city": "rio de janeiro",
                "customer_state": "RJ",
            },
            {
                "customer_id": "c3",
                "customer_unique_id": "u2",
                "customer_zip_code_prefix": "30110",
                "customer_city": "belo horizonte",
                "customer_state": "MG",
            },
            {
                "customer_id": "c4",
                "customer_unique_id": "u2",
                "customer_zip_code_prefix": "30110",
                "customer_city": "belo horizonte",
                "customer_state": "MG",
            },
            {
                "customer_id": "c5",
                "customer_unique_id": "u3",
                "customer_zip_code_prefix": "80010",
                "customer_city": "curitiba",
                "customer_state": "PR",
            },
            {
                "customer_id": "c6",
                "customer_unique_id": "u4",
                "customer_zip_code_prefix": "90010",
                "customer_city": "porto alegre",
                "customer_state": "RS",
            },
        ]
    ).to_csv(raw_dir / "olist_customers_dataset.csv", index=False)

    pd.DataFrame(
        [
            {
                "order_id": "o1",
                "customer_id": "c1",
                "order_status": "delivered",
                "order_purchase_timestamp": "2018-01-10 10:00:00",
                "order_approved_at": "2018-01-10 10:15:00",
                "order_delivered_carrier_date": "2018-01-11 12:00:00",
                "order_delivered_customer_date": "2018-01-15 12:00:00",
                "order_estimated_delivery_date": "2018-01-20 00:00:00",
            },
            {
                "order_id": "o2",
                "customer_id": "c2",
                "order_status": "delivered",
                "order_purchase_timestamp": "2018-03-01 09:00:00",
                "order_approved_at": "2018-03-01 09:10:00",
                "order_delivered_carrier_date": "2018-03-02 10:00:00",
                "order_delivered_customer_date": "2018-03-05 10:00:00",
                "order_estimated_delivery_date": "2018-03-10 00:00:00",
            },
            {
                "order_id": "o3",
                "customer_id": "c3",
                "order_status": "delivered",
                "order_purchase_timestamp": "2018-02-01 12:00:00",
                "order_approved_at": "2018-02-01 12:15:00",
                "order_delivered_carrier_date": "2018-02-03 12:00:00",
                "order_delivered_customer_date": "2018-02-13 00:00:00",
                "order_estimated_delivery_date": "2018-02-10 00:00:00",
            },
            {
                "order_id": "o4",
                "customer_id": "c4",
                "order_status": "canceled",
                "order_purchase_timestamp": "2018-02-20 14:00:00",
                "order_approved_at": "2018-02-20 14:10:00",
                "order_delivered_carrier_date": None,
                "order_delivered_customer_date": None,
                "order_estimated_delivery_date": "2018-03-01 00:00:00",
            },
            {
                "order_id": "o5",
                "customer_id": "c5",
                "order_status": "delivered",
                "order_purchase_timestamp": "2018-04-01 11:00:00",
                "order_approved_at": "2018-04-01 11:20:00",
                "order_delivered_carrier_date": "2018-04-02 11:00:00",
                "order_delivered_customer_date": None,
                "order_estimated_delivery_date": "2018-04-12 00:00:00",
            },
            {
                "order_id": "o6",
                "customer_id": "c6",
                "order_status": "delivered",
                "order_purchase_timestamp": "2018-04-05 16:00:00",
                "order_approved_at": "2018-04-05 16:05:00",
                "order_delivered_carrier_date": "2018-04-06 16:00:00",
                "order_delivered_customer_date": "2018-04-10 16:00:00",
                "order_estimated_delivery_date": "2018-04-20 00:00:00",
            },
        ]
    ).to_csv(raw_dir / "olist_orders_dataset.csv", index=False)

    pd.DataFrame(
        [
            {
                "order_id": "o1",
                "order_item_id": 1,
                "product_id": "p1",
                "seller_id": "s1",
                "shipping_limit_date": "2018-01-12 10:00:00",
                "price": 90.0,
                "freight_value": 10.0,
            },
            {
                "order_id": "o2",
                "order_item_id": 1,
                "product_id": "p1",
                "seller_id": "s1",
                "shipping_limit_date": "2018-03-03 09:00:00",
                "price": 50.0,
                "freight_value": 10.0,
            },
            {
                "order_id": "o3",
                "order_item_id": 1,
                "product_id": "p1",
                "seller_id": "s2",
                "shipping_limit_date": "2018-02-04 12:00:00",
                "price": 80.0,
                "freight_value": 15.0,
            },
            {
                "order_id": "o5",
                "order_item_id": 1,
                "product_id": "p_null",
                "seller_id": "s2",
                "shipping_limit_date": "2018-04-03 11:00:00",
                "price": 40.0,
                "freight_value": 5.0,
            },
            {
                "order_id": "o6",
                "order_item_id": 1,
                "product_id": "p_null",
                "seller_id": "s1",
                "shipping_limit_date": "2018-04-07 16:00:00",
                "price": 25.0,
                "freight_value": 5.0,
            },
            {
                "order_id": "o6",
                "order_item_id": 2,
                "product_id": "p_unmapped",
                "seller_id": "s2",
                "shipping_limit_date": "2018-04-07 16:00:00",
                "price": 35.0,
                "freight_value": 7.0,
            },
        ]
    ).to_csv(raw_dir / "olist_order_items_dataset.csv", index=False)

    pd.DataFrame(
        [
            {
                "order_id": "o1",
                "payment_sequential": 1,
                "payment_type": "credit_card",
                "payment_installments": 3,
                "payment_value": 60.0,
            },
            {
                "order_id": "o1",
                "payment_sequential": 2,
                "payment_type": "voucher",
                "payment_installments": 1,
                "payment_value": 40.0,
            },
            {
                "order_id": "o2",
                "payment_sequential": 1,
                "payment_type": "boleto",
                "payment_installments": 1,
                "payment_value": 60.0,
            },
            {
                "order_id": "o3",
                "payment_sequential": 1,
                "payment_type": "credit_card",
                "payment_installments": 2,
                "payment_value": 95.0,
            },
            {
                "order_id": "o4",
                "payment_sequential": 1,
                "payment_type": "credit_card",
                "payment_installments": 1,
                "payment_value": 20.0,
            },
            {
                "order_id": "o6",
                "payment_sequential": 1,
                "payment_type": "debit_card",
                "payment_installments": 1,
                "payment_value": 72.0,
            },
        ]
    ).to_csv(raw_dir / "olist_order_payments_dataset.csv", index=False)

    pd.DataFrame(
        [
            {
                "review_id": "r1_old",
                "order_id": "o1",
                "review_score": 2,
                "review_comment_title": None,
                "review_comment_message": None,
                "review_creation_date": "2018-01-16 00:00:00",
                "review_answer_timestamp": "2018-01-16 12:00:00",
            },
            {
                "review_id": "r1_new",
                "order_id": "o1",
                "review_score": 5,
                "review_comment_title": "Great",
                "review_comment_message": "Fixed",
                "review_creation_date": "2018-01-17 00:00:00",
                "review_answer_timestamp": "2018-01-17 12:00:00",
            },
            {
                "review_id": "r3",
                "order_id": "o3",
                "review_score": 1,
                "review_comment_title": "Late",
                "review_comment_message": "Arrived late",
                "review_creation_date": "2018-02-14 00:00:00",
                "review_answer_timestamp": "2018-02-14 10:00:00",
            },
        ]
    ).to_csv(raw_dir / "olist_order_reviews_dataset.csv", index=False)

    pd.DataFrame(
        [
            {
                "product_id": "p1",
                "product_category_name": "beleza_saude",
                "product_name_lenght": 20,
                "product_description_lenght": 150,
                "product_photos_qty": 2,
                "product_weight_g": 200.0,
                "product_length_cm": 15.0,
                "product_height_cm": 10.0,
                "product_width_cm": 10.0,
            },
            {
                "product_id": "p_null",
                "product_category_name": None,
                "product_name_lenght": None,
                "product_description_lenght": None,
                "product_photos_qty": None,
                "product_weight_g": 300.0,
                "product_length_cm": 20.0,
                "product_height_cm": 10.0,
                "product_width_cm": 10.0,
            },
            {
                "product_id": "p_unmapped",
                "product_category_name": "portateis_cozinha_e_preparadores_de_alimentos",
                "product_name_lenght": 30,
                "product_description_lenght": 250,
                "product_photos_qty": 3,
                "product_weight_g": 1200.0,
                "product_length_cm": 30.0,
                "product_height_cm": 25.0,
                "product_width_cm": 20.0,
            },
        ]
    ).to_csv(raw_dir / "olist_products_dataset.csv", index=False)

    pd.DataFrame(
        [
            {
                "seller_id": "s1",
                "seller_zip_code_prefix": "01001",
                "seller_city": "sao paulo",
                "seller_state": "SP",
            },
            {
                "seller_id": "s2",
                "seller_zip_code_prefix": "30110",
                "seller_city": "belo horizonte",
                "seller_state": "MG",
            },
        ]
    ).to_csv(raw_dir / "olist_sellers_dataset.csv", index=False)

    pd.DataFrame(
        [
            {
                "product_category_name": "beleza_saude",
                "product_category_name_english": "health_beauty",
            }
        ]
    ).to_csv(raw_dir / "product_category_name_translation.csv", index=False)

    pd.DataFrame(
        [
            {
                "geolocation_zip_code_prefix": "01001",
                "geolocation_lat": -23.55,
                "geolocation_lng": -46.63,
                "geolocation_city": "sao paulo",
                "geolocation_state": "SP",
            }
        ]
    ).to_csv(raw_dir / "olist_geolocation_dataset.csv", index=False)

    db_path = tmp_path / "olist_test.db"
    load_raw_to_sqlite(raw_dir, db_path)
    return db_path


def test_build_star_schema_and_reconcile(tmp_path: Path) -> None:
    db_path = _create_full_synthetic_olist_db(tmp_path)

    counts = build_star_schema(db_path)

    assert counts == {
        "dim_date": 101,  # 2018-01-10 through 2018-04-20 inclusive
        "dim_customer": 4,
        "dim_product": 3,
        "dim_seller": 2,
        "fact_orders": 6,
        "fact_items": 6,
    }

    report = run_reconciliation(db_path)
    assert report["all_passed"] is True
    assert all(chk["passed"] for chk in report["checks"])
    assert len(report["spot_checks"]) == 3
    assert all(sc["match"] for sc in report["spot_checks"])

    md = render_reconciliation_markdown(report)
    assert "**Overall Status:** **PASS**" in md


def test_star_schema_handles_olist_edge_cases(tmp_path: Path) -> None:
    db_path = _create_full_synthetic_olist_db(tmp_path)
    build_star_schema(db_path)

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        # u1: multi-address customer resolves to latest address (RJ), repeat delivered = 1
        u1 = conn.execute(
            "SELECT * FROM dim_customer WHERE customer_unique_id = 'u1'"
        ).fetchone()
        assert u1["customer_city"] == "rio de janeiro"
        assert u1["customer_state"] == "RJ"
        assert u1["total_orders_all"] == 2
        assert u1["total_orders_delivered"] == 2
        assert u1["is_repeat_delivered"] == 1
        assert u1["first_delivered_cohort_month"] == "2018-01"

        # o1: 2 reviews deduplicated to latest (score 5), 2 payments summed (100.0), seq = 1
        o1 = conn.execute("SELECT * FROM fact_orders WHERE order_id = 'o1'").fetchone()
        assert o1["review_score"] == 5
        assert o1["payment_value_brl"] == 100.0
        assert o1["payment_count"] == 2
        assert o1["primary_payment_type"] == "credit_card"
        assert o1["delivered_order_seq"] == 1

        o2 = conn.execute("SELECT * FROM fact_orders WHERE order_id = 'o2'").fetchone()
        assert o2["delivered_order_seq"] == 2

        # u2: 1 delivered (3 days late) + 1 canceled (0 items, no delivered seq)
        u2 = conn.execute(
            "SELECT * FROM dim_customer WHERE customer_unique_id = 'u2'"
        ).fetchone()
        assert u2["total_orders_all"] == 2
        assert u2["total_orders_delivered"] == 1
        assert u2["is_repeat_delivered"] == 0

        o3 = conn.execute("SELECT * FROM fact_orders WHERE order_id = 'o3'").fetchone()
        assert o3["delivery_delay_days"] == 3.0
        assert o3["is_late_delivery"] == 1

        o4 = conn.execute("SELECT * FROM fact_orders WHERE order_id = 'o4'").fetchone()
        assert o4["order_status"] == "canceled"
        assert o4["delivered_order_seq"] is None
        assert o4["items_revenue_brl"] == 0.0
        assert o4["payment_value_brl"] == 20.0

        # o5: missing delivered date -> NULL delay, 0 payment rows -> 0.0
        o5 = conn.execute("SELECT * FROM fact_orders WHERE order_id = 'o5'").fetchone()
        assert o5["delivery_delay_days"] is None
        assert o5["is_late_delivery"] is None
        assert o5["payment_value_brl"] == 0.0
        assert o5["payment_count"] == 0
        assert o5["primary_payment_type"] is None

        # dim_product category mapping
        cats = dict(
            conn.execute(
                "SELECT product_id, product_category_en FROM dim_product"
            ).fetchall()
        )
        assert cats == {
            "p1": "health_beauty",
            "p_null": "unknown",
            "p_unmapped": "small_kitchen_appliances",
        }
    finally:
        conn.close()


def test_build_star_schema_is_idempotent(tmp_path: Path) -> None:
    db_path = _create_full_synthetic_olist_db(tmp_path)

    first = build_star_schema(db_path)
    second = build_star_schema(db_path)

    assert first == second


def test_validate_sql_identifier_allowlist() -> None:
    import pytest
    from src.config import validate_sql_identifier

    assert validate_sql_identifier("fact_orders") == "fact_orders"
    assert validate_sql_identifier("mart_cohort_retention") == "mart_cohort_retention"
    for bad in ("fact_orders; DROP TABLE dim_date", "unknown_table", ""):
        with pytest.raises(ValueError, match="Disallowed"):
            validate_sql_identifier(bad)
