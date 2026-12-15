"""Unit tests for Phase 3 SQL analytics marts, logistic regression, churn scoring, and heatmap."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from src.analyze import (
    compute_roc_auc,
    fit_repeat_driver_logit,
    plot_cohort_heatmap,
    run_analytics_sql,
    run_phase3_pipeline,
    score_churn_risk,
)
from src.build_warehouse import build_star_schema
from src.load_raw import load_raw_to_sqlite


def _write_and_build_fixture_db(
    tmp_path: Path,
    customers_rows: list[dict],
    orders_rows: list[dict],
    items_rows: list[dict],
    payments_rows: list[dict],
    reviews_rows: list[dict],
    products_rows: list[dict],
    sellers_rows: list[dict],
) -> Path:
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    pd.DataFrame(customers_rows).to_csv(raw_dir / "olist_customers_dataset.csv", index=False)
    pd.DataFrame(orders_rows).to_csv(raw_dir / "olist_orders_dataset.csv", index=False)
    pd.DataFrame(items_rows).to_csv(raw_dir / "olist_order_items_dataset.csv", index=False)
    pd.DataFrame(payments_rows).to_csv(raw_dir / "olist_order_payments_dataset.csv", index=False)
    pd.DataFrame(reviews_rows).to_csv(raw_dir / "olist_order_reviews_dataset.csv", index=False)
    pd.DataFrame(products_rows).to_csv(raw_dir / "olist_products_dataset.csv", index=False)
    pd.DataFrame(sellers_rows).to_csv(raw_dir / "olist_sellers_dataset.csv", index=False)
    pd.DataFrame(
        [{"product_category_name": "beleza_saude", "product_category_name_english": "health_beauty"}]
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

    db_path = tmp_path / "analytics_test.db"
    load_raw_to_sqlite(raw_dir, db_path)
    build_star_schema(db_path)
    return db_path


def _build_hand_computed_kpi_db(tmp_path: Path) -> Path:
    """Build 7-customer fixture with exact known 90-day censoring, funnel, and RFM totals."""
    order_specs = [
        # u1: 2 orders at identical timestamp (counts in incl_same_day & <24h, excluded from strict >0d)
        ("o1", "c1", "u1", "delivered", "2018-01-10 10:00:00", "2018-01-14 10:00:00", "2018-01-18 00:00:00", 100.0, 5),
        ("o2", "c2", "u1", "delivered", "2018-01-10 10:00:00", "2018-01-15 10:00:00", "2018-01-18 00:00:00", 50.0, 5),
        # u2: 2 orders 45 days apart (counts in both 90d metrics and >24h repeat)
        ("o3", "c3", "u2", "delivered", "2018-01-15 10:00:00", "2018-01-18 10:00:00", "2018-01-20 00:00:00", 80.0, 5),
        ("o4", "c4", "u2", "delivered", "2018-03-01 10:00:00", "2018-03-05 10:00:00", "2018-03-10 00:00:00", 40.0, 4),
        # u3: 2 orders 120 days apart (repeat customer, NOT retained within 90 days)
        ("o5", "c5", "u3", "delivered", "2018-01-20 10:00:00", "2018-01-24 10:00:00", "2018-01-25 00:00:00", 70.0, 4),
        ("o6", "c6", "u3", "delivered", "2018-05-20 10:00:00", "2018-05-25 10:00:00", "2018-05-28 00:00:00", 30.0, 5),
        # u4: 1 delivered order only (eligible 90d, late delivery, low review)
        ("o7", "c7", "u4", "delivered", "2018-01-25 10:00:00", "2018-02-05 10:00:00", "2018-02-01 00:00:00", 60.0, 1),
        # u5, u6: recent cohorts (not eligible 90d vs max_ts = 2018-06-20 12:00:00)
        ("o8", "c8", "u5", "delivered", "2018-06-10 10:00:00", "2018-06-14 10:00:00", "2018-06-18 00:00:00", 90.0, 5),
        ("o9", "c9", "u6", "delivered", "2018-06-20 12:00:00", "2018-06-24 12:00:00", "2018-06-28 00:00:00", 110.0, 5),
        # u7: canceled order only (in All Customers stage = 7, excluded from delivered KPIs = 6)
        ("o10", "c10", "u7", "canceled", "2018-02-01 10:00:00", None, "2018-02-10 00:00:00", 25.0, 1),
    ]

    customers_rows = [
        {
            "customer_id": cid,
            "customer_unique_id": uid,
            "customer_zip_code_prefix": "01001",
            "customer_city": "sao paulo",
            "customer_state": "SP",
        }
        for _, cid, uid, *_ in order_specs
    ]
    orders_rows = [
        {
            "order_id": oid,
            "customer_id": cid,
            "order_status": status,
            "order_purchase_timestamp": ts,
            "order_approved_at": ts,
            "order_delivered_carrier_date": ts,
            "order_delivered_customer_date": deliv_ts,
            "order_estimated_delivery_date": est_ts,
        }
        for oid, cid, _, status, ts, deliv_ts, est_ts, _, _ in order_specs
    ]
    items_rows = [
        {
            "order_id": oid,
            "order_item_id": 1,
            "product_id": "p1",
            "seller_id": "s1",
            "shipping_limit_date": ts,
            "price": price,
            "freight_value": 10.0,
        }
        for oid, _, _, _, ts, _, _, price, _ in order_specs
    ]
    payments_rows = [
        {
            "order_id": oid,
            "payment_sequential": 1,
            "payment_type": "credit_card",
            "payment_installments": 1,
            "payment_value": price + 10.0,
        }
        for oid, _, _, _, _, _, _, price, _ in order_specs
    ]
    reviews_rows = [
        {
            "review_id": f"rev_{oid}",
            "order_id": oid,
            "review_score": score,
            "review_comment_title": None,
            "review_comment_message": None,
            "review_creation_date": ts,
            "review_answer_timestamp": ts,
        }
        for oid, _, _, _, ts, _, _, _, score in order_specs
    ]
    products_rows = [
        {
            "product_id": "p1",
            "product_category_name": "beleza_saude",
            "product_name_lenght": 20,
            "product_description_lenght": 100,
            "product_photos_qty": 1,
            "product_weight_g": 200.0,
            "product_length_cm": 15.0,
            "product_height_cm": 10.0,
            "product_width_cm": 10.0,
        }
    ]
    sellers_rows = [
        {
            "seller_id": "s1",
            "seller_zip_code_prefix": "01001",
            "seller_city": "sao paulo",
            "seller_state": "SP",
        }
    ]
    return _write_and_build_fixture_db(
        tmp_path,
        customers_rows,
        orders_rows,
        items_rows,
        payments_rows,
        reviews_rows,
        products_rows,
        sellers_rows,
    )


def test_sql_analytics_marts_match_hand_computed_kpis(tmp_path: Path) -> None:
    db_path = _build_hand_computed_kpi_db(tmp_path)
    counts = run_analytics_sql(db_path)

    assert counts["mart_kpi_summary"] == 1
    assert counts["mart_rfm_customers"] == 6
    assert counts["mart_first_order_features"] == 6

    conn = sqlite3.connect(db_path)
    try:
        kpi = pd.read_sql_query("SELECT * FROM mart_kpi_summary", conn).iloc[0]
        assert int(kpi["delivered_orders"]) == 9
        assert int(kpi["delivered_unique_customers"]) == 6
        assert int(kpi["repeat_customers_delivered"]) == 3
        assert float(kpi["repeat_purchase_rate_pct"]) == 50.0
        assert int(kpi["eligible_90d_customers"]) == 4
        assert int(kpi["retained_90d_incl_same_day"]) == 2
        assert float(kpi["retention_90d_incl_same_day_pct"]) == 50.0
        assert int(kpi["retained_90d_strict_gt0"]) == 1
        assert float(kpi["retention_90d_strict_gt0_pct"]) == 25.0
        assert int(kpi["repeat_within_24h_customers"]) == 1
        assert float(kpi["delivered_item_revenue_brl"]) == 630.0

        rfm_summary = pd.read_sql_query("SELECT * FROM mart_rfm_segment_summary", conn)
        assert int(rfm_summary["customer_count"].sum()) == 6
        assert round(float(rfm_summary["total_revenue_brl"].sum()), 2) == 630.0

        funnel = pd.read_sql_query(
            "SELECT stage_order, customer_count FROM mart_second_purchase_funnel ORDER BY stage_order",
            conn,
        ).set_index("stage_order")["customer_count"].to_dict()
        assert funnel == {1: 7, 2: 6, 3: 5, 4: 5, 5: 3, 6: 2}
    finally:
        conn.close()


def test_phase3_pipeline_logit_churn_and_heatmap(tmp_path: Path) -> None:
    rng = np.random.default_rng(42)
    base_dt = datetime(2018, 1, 1, 10, 0, 0)

    customers_rows: list[dict] = []
    orders_rows: list[dict] = []
    items_rows: list[dict] = []
    payments_rows: list[dict] = []
    reviews_rows: list[dict] = []

    order_idx = 0
    for i in range(120):
        uid = f"u_{i:03d}"
        cohort_offset_days = int(i % 4) * 32
        t1 = base_dt + timedelta(days=cohort_offset_days + int(i % 10))
        is_late = 1 if i % 4 == 0 else 0
        review_score = int(rng.choice([2, 3, 4])) if is_late else int(rng.choice([3, 4, 5]))
        price = float(40 + (i % 6) * 25)
        n_items = 2 if i % 5 == 0 else 1
        deliv_dt = t1 + timedelta(days=12 if is_late else 5)
        est_dt = t1 + timedelta(days=8)

        order_idx += 1
        oid1 = f"ord_{order_idx:04d}"
        cid1 = f"cust_{order_idx:04d}"
        customers_rows.append(
            {
                "customer_id": cid1,
                "customer_unique_id": uid,
                "customer_zip_code_prefix": "01001",
                "customer_city": "sao paulo",
                "customer_state": "SP",
            }
        )
        orders_rows.append(
            {
                "order_id": oid1,
                "customer_id": cid1,
                "order_status": "delivered",
                "order_purchase_timestamp": t1.strftime("%Y-%m-%d %H:%M:%S"),
                "order_approved_at": t1.strftime("%Y-%m-%d %H:%M:%S"),
                "order_delivered_carrier_date": (t1 + timedelta(days=1)).strftime("%Y-%m-%d %H:%M:%S"),
                "order_delivered_customer_date": deliv_dt.strftime("%Y-%m-%d %H:%M:%S"),
                "order_estimated_delivery_date": est_dt.strftime("%Y-%m-%d %H:%M:%S"),
            }
        )
        for item_seq in range(1, n_items + 1):
            items_rows.append(
                {
                    "order_id": oid1,
                    "order_item_id": item_seq,
                    "product_id": "p1",
                    "seller_id": "s1",
                    "shipping_limit_date": t1.strftime("%Y-%m-%d %H:%M:%S"),
                    "price": price if item_seq == 1 else 20.0,
                    "freight_value": 10.0,
                }
            )
        payments_rows.append(
            {
                "order_id": oid1,
                "payment_sequential": 1,
                "payment_type": "credit_card",
                "payment_installments": 1,
                "payment_value": price + (20.0 if n_items == 2 else 0.0) + 10.0 * n_items,
            }
        )
        reviews_rows.append(
            {
                "review_id": f"rev_{oid1}",
                "order_id": oid1,
                "review_score": review_score,
                "review_comment_title": None,
                "review_comment_message": None,
                "review_creation_date": deliv_dt.strftime("%Y-%m-%d %H:%M:%S"),
                "review_answer_timestamp": deliv_dt.strftime("%Y-%m-%d %H:%M:%S"),
            }
        )

        # Create ~20% repeat buyers biased toward on-time & higher review scores
        if (not is_late and i % 3 == 0) or (is_late and i % 12 == 0):
            order_idx += 1
            oid2 = f"ord_{order_idx:04d}"
            cid2 = f"cust_{order_idx:04d}"
            t2 = t1 + timedelta(days=35)
            deliv2 = t2 + timedelta(days=5)
            est2 = t2 + timedelta(days=8)
            customers_rows.append(
                {
                    "customer_id": cid2,
                    "customer_unique_id": uid,
                    "customer_zip_code_prefix": "01001",
                    "customer_city": "sao paulo",
                    "customer_state": "SP",
                }
            )
            orders_rows.append(
                {
                    "order_id": oid2,
                    "customer_id": cid2,
                    "order_status": "delivered",
                    "order_purchase_timestamp": t2.strftime("%Y-%m-%d %H:%M:%S"),
                    "order_approved_at": t2.strftime("%Y-%m-%d %H:%M:%S"),
                    "order_delivered_carrier_date": (t2 + timedelta(days=1)).strftime("%Y-%m-%d %H:%M:%S"),
                    "order_delivered_customer_date": deliv2.strftime("%Y-%m-%d %H:%M:%S"),
                    "order_estimated_delivery_date": est2.strftime("%Y-%m-%d %H:%M:%S"),
                }
            )
            items_rows.append(
                {
                    "order_id": oid2,
                    "order_item_id": 1,
                    "product_id": "p1",
                    "seller_id": "s1",
                    "shipping_limit_date": t2.strftime("%Y-%m-%d %H:%M:%S"),
                    "price": 55.0,
                    "freight_value": 10.0,
                }
            )
            payments_rows.append(
                {
                    "order_id": oid2,
                    "payment_sequential": 1,
                    "payment_type": "credit_card",
                    "payment_installments": 1,
                    "payment_value": 65.0,
                }
            )
            reviews_rows.append(
                {
                    "review_id": f"rev_{oid2}",
                    "order_id": oid2,
                    "review_score": 5,
                    "review_comment_title": None,
                    "review_comment_message": None,
                    "review_creation_date": deliv2.strftime("%Y-%m-%d %H:%M:%S"),
                    "review_answer_timestamp": deliv2.strftime("%Y-%m-%d %H:%M:%S"),
                }
            )

    db_path = _write_and_build_fixture_db(
        tmp_path,
        customers_rows,
        orders_rows,
        items_rows,
        payments_rows,
        reviews_rows,
        products_rows=[
            {
                "product_id": "p1",
                "product_category_name": "beleza_saude",
                "product_name_lenght": 20,
                "product_description_lenght": 100,
                "product_photos_qty": 1,
                "product_weight_g": 200.0,
                "product_length_cm": 15.0,
                "product_height_cm": 10.0,
                "product_width_cm": 10.0,
            }
        ],
        sellers_rows=[
            {
                "seller_id": "s1",
                "seller_zip_code_prefix": "01001",
                "seller_city": "sao paulo",
                "seller_state": "SP",
            }
        ],
    )

    report_out = tmp_path / "phase3_report.md"
    heatmap_out = tmp_path / "cohort_heatmap.png"

    res = run_phase3_pipeline(
        db_path=db_path,
        report_path=report_out,
        heatmap_path=heatmap_out,
    )

    assert res["model_result"]["n_obs"] == 120
    assert 0.0 <= res["model_result"]["roc_auc"] <= 1.0
    assert not res["model_result"]["coefficients"].empty
    assert int(res["churn_summary"]["customer_count"].sum()) == 120
    assert heatmap_out.is_file() and heatmap_out.stat().st_size > 0
    assert report_out.is_file() and "Correlation ≠ Causation" in report_out.read_text(encoding="utf-8")

    conn = sqlite3.connect(db_path)
    try:
        scores = pd.read_sql_query("SELECT churn_risk_score FROM mart_customer_churn_risk", conn)[
            "churn_risk_score"
        ]
        assert len(scores) == 120
        assert (scores >= 0.0).all() and (scores <= 100.0).all()
    finally:
        conn.close()


def test_compute_roc_auc_matches_perfect_and_degenerate_cases() -> None:
    assert compute_roc_auc(np.array([0, 0, 1, 1]), np.array([0.1, 0.2, 0.8, 0.9])) == 1.0
    assert np.isnan(compute_roc_auc(np.array([0, 0, 0]), np.array([0.1, 0.2, 0.3])))
