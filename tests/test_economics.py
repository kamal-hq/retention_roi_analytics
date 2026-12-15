"""Unit tests for Phase 4 segment LTV, campaign ROI simulator, and Excel workbook."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import openpyxl
import pandas as pd
import pytest

from src.analyze import run_analytics_sql
from src.economics import (
    CampaignScenario,
    build_sensitivity_grid,
    run_phase4_pipeline,
    simulate_campaign,
)
from tests.test_analytics import _build_hand_computed_kpi_db


def test_simulate_campaign_exact_breakeven_math() -> None:
    scenario = CampaignScenario(
        scenario_id="TEST_BE",
        scenario_name="Exact Break-Even",
        target_segment="Test Segment",
        audience_size=1000,
        expected_aov_brl=100.0,
        gross_margin_pct=0.30,
        discount_pct=0.10,
        contact_cost_per_customer_brl=0.50,
        fixed_cost_brl=500.0,
        expected_uplift_pct=0.05,
    )

    res = simulate_campaign(scenario)

    assert res["campaign_cost_brl"] == 1000.0
    assert res["contribution_per_order_brl"] == 20.0
    assert res["incremental_orders"] == 50.0
    assert res["incremental_gross_revenue_brl"] == 5000.0
    assert res["discount_cost_brl"] == 500.0
    assert res["incremental_gross_profit_brl"] == 1000.0
    assert res["net_profit_brl"] == 0.0
    assert res["roi_pct"] == 0.0
    assert res["breakeven_uplift_pp"] == 5.0
    assert res["is_profitable"] is False


def test_simulate_campaign_unprofitable_when_discount_ge_margin() -> None:
    scenario = CampaignScenario(
        scenario_id="TEST_NEG",
        scenario_name="Underwater Margin",
        target_segment="Test Segment",
        audience_size=500,
        expected_aov_brl=100.0,
        gross_margin_pct=0.10,
        discount_pct=0.15,
        contact_cost_per_customer_brl=0.50,
        fixed_cost_brl=200.0,
        expected_uplift_pct=0.05,
    )

    res = simulate_campaign(scenario)

    assert res["contribution_per_order_brl"] < 0
    assert res["breakeven_uplift_pct"] is None
    assert res["breakeven_uplift_pp"] is None
    assert res["is_profitable"] is False
    assert res["net_profit_brl"] < 0


def test_simulate_campaign_rejects_invalid_inputs() -> None:
    bad = CampaignScenario(
        scenario_id="BAD",
        scenario_name="Bad Audience",
        target_segment="Test",
        audience_size=0,
        expected_aov_brl=100.0,
        gross_margin_pct=0.30,
        discount_pct=0.05,
        contact_cost_per_customer_brl=0.10,
        fixed_cost_brl=100.0,
        expected_uplift_pct=0.02,
    )
    with pytest.raises(ValueError):
        simulate_campaign(bad)


def test_sensitivity_grid_monotonicity() -> None:
    base = CampaignScenario(
        scenario_id="S1",
        scenario_name="Base",
        target_segment="Test",
        audience_size=2000,
        expected_aov_brl=120.0,
        gross_margin_pct=0.30,
        discount_pct=0.05,
        contact_cost_per_customer_brl=0.20,
        fixed_cost_brl=500.0,
        expected_uplift_pct=0.02,
    )
    uplifts = [0.01, 0.02, 0.03]
    margins = [0.20, 0.30, 0.40]

    grid = build_sensitivity_grid(base, uplift_grid=uplifts, margin_grid=margins)

    assert len(grid) == 9
    for margin_pp, grp in grid.groupby("gross_margin_pp"):
        ordered = grp.sort_values("uplift_pp")["net_profit_brl"].tolist()
        assert ordered == sorted(ordered) and ordered[0] < ordered[-1]
    for uplift_pp, grp in grid.groupby("uplift_pp"):
        ordered = grp.sort_values("gross_margin_pp")["net_profit_brl"].tolist()
        assert ordered == sorted(ordered) and ordered[0] < ordered[-1]


def test_phase4_pipeline_persists_marts_report_and_live_formula_excel(tmp_path: Path) -> None:
    db_path = _build_hand_computed_kpi_db(tmp_path)
    run_analytics_sql(db_path)

    report_out = tmp_path / "phase4_report.md"
    wb_out = tmp_path / "simulator.xlsx"

    res = run_phase4_pipeline(
        db_path=db_path,
        report_path=report_out,
        workbook_path=wb_out,
        assumed_gross_margin_pct=0.30,
    )

    assert report_out.is_file()
    report_text = report_out.read_text(encoding="utf-8")
    assert "Modeled Scenarios ≠ Observed Facts" in report_text

    conn = sqlite3.connect(db_path)
    try:
        ltv = pd.read_sql_query("SELECT * FROM mart_segment_ltv", conn)
        scen = pd.read_sql_query("SELECT * FROM mart_campaign_scenarios", conn)
        sens = pd.read_sql_query("SELECT * FROM mart_roi_sensitivity", conn)
    finally:
        conn.close()

    assert int(ltv["customer_count"].sum()) == 6
    assert round(float(ltv["total_revenue_brl"].sum()), 2) == 630.0
    assert not scen.empty
    assert len(sens) == 25

    wb = openpyxl.load_workbook(wb_out, data_only=False)
    assert wb.sheetnames == [
        "Assumptions_and_Scenarios",
        "Segment_LTV",
        "Sensitivity_Table",
        "Notes_and_Limitations",
    ]
    ws1 = wb["Assumptions_and_Scenarios"]
    assert ws1["B3"].value == 0.30
    assert str(ws1["F7"].value) == "=$B$3"
    assert str(ws1["K7"].value).startswith("=")
    assert str(ws1["Q7"].value).startswith("=")
    assert str(ws1["S7"].value).startswith("=IF(")

    ws2 = wb["Segment_LTV"]
    assert str(ws2["I5"].value).startswith("=E5*Assumptions_and_Scenarios!$B$3")

    ws3 = wb["Sensitivity_Table"]
    assert str(ws3["B5"].value).startswith("=")
    assert str(ws3["B11"].value).startswith("=IF(")
    assert res["workbook_path"] == str(wb_out)
