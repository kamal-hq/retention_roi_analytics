"""Unit tests for Phase 5 Power BI CSV export and executive chart rendering."""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from src.analyze import run_phase3_pipeline
from src.build_warehouse import build_star_schema
from src.deliver import run_phase5_deliverables
from src.economics import run_phase4_pipeline
from src.load_raw import load_raw_to_sqlite


def _build_full_pipeline_test_db(tmp_path: Path) -> Path:
    """Create a 60-customer synthetic Olist DB supporting Phases 3, 4, and 5."""
    rng = np.random.default_rng(7)
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    base_dt = datetime(2018, 1, 1, 10, 0, 0)

    customers_rows: list[dict] = []
    orders_rows: list[dict] = []
    items_rows: list[dict] = []
    payments_rows: list[dict] = []
    reviews_rows: list[dict] = []

    ord_idx = 0
    for i in range(60):
        uid = f"u_{i:03d}"
        t1 = base_dt + timedelta(days=(i % 3) * 35 + (i % 8))
        is_late = 1 if i % 4 == 0 else 0
        review_score = int(rng.choice([1, 2])) if is_late else int(rng.choice([4, 5]))
        n_items = 2 if i % 5 == 0 else 1
        price = float(60 + (i % 5) * 45)
        prod_id = "p_bed" if i % 2 == 0 else "p_health"
        deliv_dt = t1 + timedelta(days=12 if is_late else 4)
        est_dt = t1 + timedelta(days=8)

        ord_idx += 1
        oid1 = f"o_{ord_idx:04d}"
        cid1 = f"c_{ord_idx:04d}"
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
                    "product_id": prod_id,
                    "seller_id": "s1",
                    "shipping_limit_date": t1.strftime("%Y-%m-%d %H:%M:%S"),
                    "price": price if item_seq == 1 else 25.0,
                    "freight_value": 10.0,
                }
            )
        payments_rows.append(
            {
                "order_id": oid1,
                "payment_sequential": 1,
                "payment_type": "credit_card",
                "payment_installments": 1,
                "payment_value": price + (25.0 if n_items == 2 else 0.0) + 10.0 * n_items,
            }
        )
        reviews_rows.append(
            {
                "review_id": f"r_{oid1}",
                "order_id": oid1,
                "review_score": review_score,
                "review_comment_title": None,
                "review_comment_message": None,
                "review_creation_date": deliv_dt.strftime("%Y-%m-%d %H:%M:%S"),
                "review_answer_timestamp": deliv_dt.strftime("%Y-%m-%d %H:%M:%S"),
            }
        )

        # Create repeat orders across multiple cohorts without perfect separation
        if i % 4 == 1 or (i % 9 == 0 and not is_late):
            ord_idx += 1
            oid2 = f"o_{ord_idx:04d}"
            cid2 = f"c_{ord_idx:04d}"
            t2 = t1 + timedelta(days=32 if i % 6 == 0 else 100)
            deliv2 = t2 + timedelta(days=4)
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
                    "product_id": prod_id,
                    "seller_id": "s1",
                    "shipping_limit_date": t2.strftime("%Y-%m-%d %H:%M:%S"),
                    "price": 80.0,
                    "freight_value": 10.0,
                }
            )
            payments_rows.append(
                {
                    "order_id": oid2,
                    "payment_sequential": 1,
                    "payment_type": "credit_card",
                    "payment_installments": 1,
                    "payment_value": 90.0,
                }
            )
            reviews_rows.append(
                {
                    "review_id": f"r_{oid2}",
                    "order_id": oid2,
                    "review_score": 5,
                    "review_comment_title": None,
                    "review_comment_message": None,
                    "review_creation_date": deliv2.strftime("%Y-%m-%d %H:%M:%S"),
                    "review_answer_timestamp": deliv2.strftime("%Y-%m-%d %H:%M:%S"),
                }
            )

    pd.DataFrame(customers_rows).to_csv(raw_dir / "olist_customers_dataset.csv", index=False)
    pd.DataFrame(orders_rows).to_csv(raw_dir / "olist_orders_dataset.csv", index=False)
    pd.DataFrame(items_rows).to_csv(raw_dir / "olist_order_items_dataset.csv", index=False)
    pd.DataFrame(payments_rows).to_csv(raw_dir / "olist_order_payments_dataset.csv", index=False)
    pd.DataFrame(reviews_rows).to_csv(raw_dir / "olist_order_reviews_dataset.csv", index=False)
    pd.DataFrame(
        [
            {
                "product_id": "p_bed",
                "product_category_name": "cama_mesa_banho",
                "product_name_lenght": 20,
                "product_description_lenght": 100,
                "product_photos_qty": 1,
                "product_weight_g": 200.0,
                "product_length_cm": 15.0,
                "product_height_cm": 10.0,
                "product_width_cm": 10.0,
            },
            {
                "product_id": "p_health",
                "product_category_name": "beleza_saude",
                "product_name_lenght": 20,
                "product_description_lenght": 100,
                "product_photos_qty": 1,
                "product_weight_g": 200.0,
                "product_length_cm": 15.0,
                "product_height_cm": 10.0,
                "product_width_cm": 10.0,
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
            }
        ]
    ).to_csv(raw_dir / "olist_sellers_dataset.csv", index=False)
    pd.DataFrame(
        [
            {"product_category_name": "cama_mesa_banho", "product_category_name_english": "bed_bath_table"},
            {"product_category_name": "beleza_saude", "product_category_name_english": "health_beauty"},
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

    db_path = tmp_path / "deliver_test.db"
    load_raw_to_sqlite(raw_dir, db_path)
    build_star_schema(db_path)
    run_phase3_pipeline(
        db_path=db_path,
        report_path=tmp_path / "p3.md",
        heatmap_path=tmp_path / "heatmap.png",
    )
    run_phase4_pipeline(
        db_path=db_path,
        report_path=tmp_path / "p4.md",
        workbook_path=tmp_path / "sim.xlsx",
    )
    return db_path


def test_phase5_deliverables_export_csvs_and_render_charts(tmp_path: Path) -> None:
    db_path = _build_full_pipeline_test_db(tmp_path)
    export_dir = tmp_path / "pbi_exports"
    figures_dir = tmp_path / "figures"

    res = run_phase5_deliverables(
        db_path=db_path,
        export_dir=export_dir,
        figures_dir=figures_dir,
    )

    expected_csvs = {
        "mart_kpi_summary.csv",
        "mart_cohort_retention.csv",
        "mart_rfm_segment_summary.csv",
        "mart_second_purchase_funnel.csv",
        "mart_reorder_timing_buckets.csv",
        "mart_customer_churn_risk.csv",
        "mart_churn_risk_summary.csv",
        "mart_segment_ltv.csv",
        "mart_campaign_scenarios.csv",
        "mart_roi_sensitivity.csv",
        "mart_category_repeat_rates.csv",
    }
    assert set(res["export_counts"].keys()) == expected_csvs
    for fname in expected_csvs:
        fpath = export_dir / fname
        assert fpath.is_file()
        assert res["export_counts"][fname] > 0

    churn_summary = pd.read_csv(export_dir / "mart_churn_risk_summary.csv")
    assert len(churn_summary) <= 28
    assert "customer_unique_id" not in churn_summary.columns
    assert int(churn_summary["customer_count"].sum()) == 60

    assert len(res["chart_paths"]) == 3
    for chart_str in res["chart_paths"]:
        cpath = Path(chart_str)
        assert cpath.is_file() and cpath.stat().st_size > 0
