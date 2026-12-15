"""Phase 4 campaign economics: Segment LTV, ROI simulator, sensitivity grids, and Excel workbook."""

from __future__ import annotations

import argparse
import sqlite3
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import openpyxl
import pandas as pd
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

from src.config import (
    ANALYTICS_MART_TABLES,
    DEFAULT_DB_PATH,
    DEFAULT_ECONOMICS_REPORT_PATH,
    DEFAULT_ROI_WORKBOOK_PATH,
)

DEFAULT_ASSUMED_GROSS_MARGIN = 0.30
DEFAULT_UPLIFT_GRID: tuple[float, ...] = (0.005, 0.010, 0.015, 0.020, 0.030)
DEFAULT_MARGIN_GRID: tuple[float, ...] = (0.20, 0.25, 0.30, 0.35, 0.40)


@dataclass(frozen=True)
class CampaignScenario:
    """Editable input specification for a modeled retention campaign scenario."""

    scenario_id: str
    scenario_name: str
    target_segment: str
    audience_size: int
    expected_aov_brl: float
    gross_margin_pct: float
    discount_pct: float
    contact_cost_per_customer_brl: float
    fixed_cost_brl: float
    expected_uplift_pct: float
    notes: str = ""


def simulate_campaign(scenario: CampaignScenario) -> dict[str, Any]:
    """Compute incremental orders, profit, ROI %, and break-even uplift for a scenario."""
    if scenario.audience_size <= 0:
        raise ValueError("audience_size must be positive.")
    if scenario.expected_aov_brl <= 0:
        raise ValueError("expected_aov_brl must be positive.")
    if not (0.0 <= scenario.gross_margin_pct <= 1.0):
        raise ValueError("gross_margin_pct must be between 0 and 1.")
    if not (0.0 <= scenario.discount_pct <= 1.0):
        raise ValueError("discount_pct must be between 0 and 1.")
    if scenario.contact_cost_per_customer_brl < 0 or scenario.fixed_cost_brl < 0:
        raise ValueError("Campaign costs cannot be negative.")
    if not (0.0 <= scenario.expected_uplift_pct <= 1.0):
        raise ValueError("expected_uplift_pct must be between 0 and 1.")

    n = int(scenario.audience_size)
    aov = float(scenario.expected_aov_brl)
    margin = float(scenario.gross_margin_pct)
    discount = float(scenario.discount_pct)
    contact_cost = float(scenario.contact_cost_per_customer_brl)
    fixed_cost = float(scenario.fixed_cost_brl)
    uplift = float(scenario.expected_uplift_pct)

    contribution_per_order = aov * (margin - discount)
    campaign_cost = fixed_cost + (n * contact_cost)
    incremental_orders = n * uplift
    incremental_gross_revenue = incremental_orders * aov
    discount_cost = incremental_orders * aov * discount
    incremental_net_revenue = incremental_gross_revenue - discount_cost
    incremental_gross_profit = incremental_orders * contribution_per_order
    net_profit = incremental_gross_profit - campaign_cost
    roi_pct = round(100.0 * net_profit / campaign_cost, 2) if campaign_cost > 0 else None

    if contribution_per_order > 0:
        breakeven_orders = campaign_cost / contribution_per_order
        breakeven_uplift_pct = breakeven_orders / n
        breakeven_uplift_pp = round(100.0 * breakeven_uplift_pct, 3)
    else:
        breakeven_orders = None
        breakeven_uplift_pct = None
        breakeven_uplift_pp = None

    return {
        "scenario_id": scenario.scenario_id,
        "scenario_name": scenario.scenario_name,
        "target_segment": scenario.target_segment,
        "audience_size": n,
        "expected_aov_brl": round(aov, 2),
        "gross_margin_pct": margin,
        "discount_pct": discount,
        "contact_cost_per_customer_brl": round(contact_cost, 2),
        "fixed_cost_brl": round(fixed_cost, 2),
        "expected_uplift_pct": uplift,
        "expected_uplift_pp": round(100.0 * uplift, 2),
        "campaign_cost_brl": round(campaign_cost, 2),
        "contribution_per_order_brl": round(contribution_per_order, 2),
        "incremental_orders": round(incremental_orders, 2),
        "incremental_gross_revenue_brl": round(incremental_gross_revenue, 2),
        "discount_cost_brl": round(discount_cost, 2),
        "incremental_net_revenue_brl": round(incremental_net_revenue, 2),
        "incremental_gross_profit_brl": round(incremental_gross_profit, 2),
        "net_profit_brl": round(net_profit, 2),
        "roi_pct": roi_pct,
        "breakeven_orders": round(breakeven_orders, 2) if breakeven_orders is not None else None,
        "breakeven_uplift_pct": breakeven_uplift_pct,
        "breakeven_uplift_pp": breakeven_uplift_pp,
        "is_profitable": bool(net_profit > 0),
        "notes": scenario.notes,
    }


def build_sensitivity_grid(
    base_scenario: CampaignScenario,
    uplift_grid: tuple[float, ...] | list[float] = DEFAULT_UPLIFT_GRID,
    margin_grid: tuple[float, ...] | list[float] = DEFAULT_MARGIN_GRID,
) -> pd.DataFrame:
    """Evaluate campaign net profit, ROI %, and break-even uplift across uplift × margin."""
    rows: list[dict[str, Any]] = []
    for uplift in uplift_grid:
        for margin in margin_grid:
            varied = CampaignScenario(
                scenario_id=base_scenario.scenario_id,
                scenario_name=base_scenario.scenario_name,
                target_segment=base_scenario.target_segment,
                audience_size=base_scenario.audience_size,
                expected_aov_brl=base_scenario.expected_aov_brl,
                gross_margin_pct=float(margin),
                discount_pct=base_scenario.discount_pct,
                contact_cost_per_customer_brl=base_scenario.contact_cost_per_customer_brl,
                fixed_cost_brl=base_scenario.fixed_cost_brl,
                expected_uplift_pct=float(uplift),
                notes=base_scenario.notes,
            )
            sim = simulate_campaign(varied)
            rows.append(
                {
                    "scenario_id": sim["scenario_id"],
                    "uplift_pct": sim["expected_uplift_pct"],
                    "uplift_pp": sim["expected_uplift_pp"],
                    "gross_margin_pct": sim["gross_margin_pct"],
                    "gross_margin_pp": round(100.0 * sim["gross_margin_pct"], 1),
                    "incremental_orders": sim["incremental_orders"],
                    "incremental_gross_profit_brl": sim["incremental_gross_profit_brl"],
                    "net_profit_brl": sim["net_profit_brl"],
                    "roi_pct": sim["roi_pct"],
                    "breakeven_uplift_pp": sim["breakeven_uplift_pp"],
                    "is_profitable": sim["is_profitable"],
                }
            )
    return pd.DataFrame(rows)


def compute_segment_ltv(
    db_path: Path,
    assumed_gross_margin_pct: float = DEFAULT_ASSUMED_GROSS_MARGIN,
) -> pd.DataFrame:
    """Compute segment historical revenue and modeled gross-margin LTV from SQLite marts."""
    if not (0.0 <= assumed_gross_margin_pct <= 1.0):
        raise ValueError("assumed_gross_margin_pct must be between 0 and 1.")

    conn = sqlite3.connect(db_path)
    try:
        df = pd.read_sql_query(
            """
            SELECT
                rfm_segment,
                COUNT(*) AS customer_count,
                ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM mart_rfm_customers), 2) AS customer_share_pct,
                ROUND(SUM(monetary_brl), 2) AS total_revenue_brl,
                ROUND(AVG(monetary_brl), 2) AS avg_hist_revenue_per_customer_brl,
                ROUND(SUM(monetary_brl) / NULLIF(SUM(frequency), 0), 2) AS avg_order_value_brl,
                ROUND(AVG(recency_days), 1) AS avg_recency_days,
                ROUND(AVG(frequency), 3) AS avg_frequency
            FROM mart_rfm_customers
            GROUP BY rfm_segment
            ORDER BY total_revenue_brl DESC
            """,
            conn,
        )
    finally:
        conn.close()

    df["assumed_gross_margin_pct"] = assumed_gross_margin_pct
    df["modeled_hist_ltv_brl"] = (df["avg_hist_revenue_per_customer_brl"] * assumed_gross_margin_pct).round(2)
    df["modeled_total_gross_profit_brl"] = (df["total_revenue_brl"] * assumed_gross_margin_pct).round(2)
    df["assumption_note"] = "Modeled assumption (COGS not in Olist)"
    return df


def build_default_scenarios_from_db(
    db_path: Path,
    assumed_gross_margin_pct: float = DEFAULT_ASSUMED_GROSS_MARGIN,
) -> list[CampaignScenario]:
    """Build DB-grounded campaign scenarios using observed audience counts and 2nd+ order AOV."""
    conn = sqlite3.connect(db_path)
    try:
        repeat_aov_row = conn.execute(
            """
            SELECT ROUND(AVG(items_revenue_brl), 2)
            FROM fact_orders
            WHERE order_status = 'delivered' AND delivered_order_seq >= 2
            """
        ).fetchone()
        fallback_aov_row = conn.execute(
            """
            SELECT ROUND(AVG(items_revenue_brl), 2)
            FROM fact_orders
            WHERE order_status = 'delivered'
            """
        ).fetchone()

        expected_aov = float(
            repeat_aov_row[0]
            if repeat_aov_row and repeat_aov_row[0] is not None
            else fallback_aov_row[0]
        )

        n_new_high_val = int(
            conn.execute(
                "SELECT COUNT(*) FROM mart_rfm_customers WHERE rfm_segment = 'New High-Value'"
            ).fetchone()[0]
        )
        n_high_prop_cat = int(
            conn.execute(
                """
                SELECT COUNT(*)
                FROM mart_first_order_features f
                JOIN mart_rfm_customers r ON f.customer_unique_id = r.customer_unique_id
                WHERE r.frequency = 1
                  AND r.r_score >= 3
                  AND f.first_category_en IN ('bed_bath_table', 'furniture_decor', 'sports_leisure')
                """
            ).fetchone()[0]
        )
        n_cooling_repeat = int(
            conn.execute(
                "SELECT COUNT(*) FROM mart_rfm_customers WHERE rfm_segment = 'Loyal Repeat (Cooling)'"
            ).fetchone()[0]
        )
        n_late_recovery = int(
            conn.execute(
                """
                SELECT COUNT(*)
                FROM mart_first_order_features
                WHERE is_late_delivery = 1 AND review_score <= 2
                """
            ).fetchone()[0]
        )
    finally:
        conn.close()

    candidates = [
        CampaignScenario(
            scenario_id="S1",
            scenario_name="New High-Value 2nd-Purchase Trigger",
            target_segment="RFM: New High-Value (F=1, R>=4, M>=4)",
            audience_size=n_new_high_val,
            expected_aov_brl=expected_aov,
            gross_margin_pct=assumed_gross_margin_pct,
            discount_pct=0.05,
            contact_cost_per_customer_brl=0.15,
            fixed_cost_brl=2000.0,
            expected_uplift_pct=0.015,
            notes="Automated post-delivery email/CRM trigger within 30-60d window + 5% voucher.",
        ),
        CampaignScenario(
            scenario_id="S2",
            scenario_name="High-Propensity Category Cross-Sell",
            target_segment="Single-order R>=3 in Home/Decor/Sports",
            audience_size=n_high_prop_cat,
            expected_aov_brl=expected_aov,
            gross_margin_pct=assumed_gross_margin_pct,
            discount_pct=0.08,
            contact_cost_per_customer_brl=0.20,
            fixed_cost_brl=2000.0,
            expected_uplift_pct=0.020,
            notes="Targets top repeat-odds categories (bed_bath_table, furniture_decor, sports_leisure).",
        ),
        CampaignScenario(
            scenario_id="S3",
            scenario_name="Cooling Repeat-Buyer Win-Back",
            target_segment="RFM: Loyal Repeat (Cooling) (F>=2, R<=3)",
            audience_size=n_cooling_repeat,
            expected_aov_brl=expected_aov,
            gross_margin_pct=assumed_gross_margin_pct,
            discount_pct=0.10,
            contact_cost_per_customer_brl=0.75,
            fixed_cost_brl=1500.0,
            expected_uplift_pct=0.040,
            notes="Higher-touch win-back offer to proven repeat buyers before lapse.",
        ),
        CampaignScenario(
            scenario_id="S4",
            scenario_name="Late-Delivery Service Recovery",
            target_segment="First Order Late + 1-2 Star Review",
            audience_size=n_late_recovery,
            expected_aov_brl=expected_aov,
            gross_margin_pct=assumed_gross_margin_pct,
            discount_pct=0.15,
            contact_cost_per_customer_brl=0.50,
            fixed_cost_brl=1500.0,
            expected_uplift_pct=0.020,
            notes="Apology credit after delivery failure; high discount margin drag tests profitability.",
        ),
    ]

    return [s for s in candidates if s.audience_size > 0]


def export_roi_workbook(
    output_path: Path,
    scenarios_df: pd.DataFrame,
    ltv_df: pd.DataFrame,
    assumed_gross_margin_pct: float = DEFAULT_ASSUMED_GROSS_MARGIN,
    uplift_grid: tuple[float, ...] = DEFAULT_UPLIFT_GRID,
    margin_grid: tuple[float, ...] = DEFAULT_MARGIN_GRID,
) -> Path:
    """Create a live-formula Excel workbook for assumptions, scenarios, LTV, and sensitivity."""
    if scenarios_df.empty:
        raise ValueError("Cannot build ROI workbook with empty scenarios.")

    wb = openpyxl.Workbook()
    header_fill = PatternFill("solid", fgColor="1F4E78")
    input_fill = PatternFill("solid", fgColor="FFF2CC")
    header_font = Font(bold=True, color="FFFFFF")
    bold_font = Font(bold=True)
    title_font = Font(bold=True, size=13)

    # Sheet 1: Assumptions_and_Scenarios
    ws1 = wb.active
    ws1.title = "Assumptions_and_Scenarios"
    ws1["A1"] = "Campaign ROI Simulator — Editable Assumptions & Scenarios (Modeled Scenarios ≠ Observed Facts)"
    ws1["A1"].font = title_font

    ws1["A3"] = "Assumed Gross Margin (%)"
    ws1["A3"].font = bold_font
    ws1["B3"] = float(assumed_gross_margin_pct)
    ws1["B3"].fill = input_fill
    ws1["B3"].number_format = "0.0%"
    ws1["A4"] = "Usage Note"
    ws1["B4"] = "Edit yellow input cells (Margin B3, Discount, Contact Cost, Fixed Cost, Uplift) to recalculate live formulas."

    headers1 = [
        "Scenario ID",
        "Scenario Name",
        "Target Segment",
        "Audience Size (N)",
        "Expected Repeat AOV (BRL)",
        "Gross Margin %",
        "Discount %",
        "Contact Cost / Cust (BRL)",
        "Fixed Cost (BRL)",
        "Expected Uplift %",
        "Campaign Cost (BRL)",
        "Contribution / Order (BRL)",
        "Incremental Orders",
        "Incremental Gross Revenue (BRL)",
        "Discount Cost (BRL)",
        "Incremental Gross Profit (BRL)",
        "Net Profit (BRL)",
        "ROI %",
        "Break-Even Uplift %",
        "Notes",
    ]
    for col_idx, text in enumerate(headers1, start=1):
        cell = ws1.cell(row=6, column=col_idx, value=text)
        cell.font = header_font
        cell.fill = header_fill

    for idx, row in scenarios_df.reset_index(drop=True).iterrows():
        r = 7 + idx
        ws1.cell(row=r, column=1, value=row["scenario_id"])
        ws1.cell(row=r, column=2, value=row["scenario_name"])
        ws1.cell(row=r, column=3, value=row["target_segment"])

        c_aud = ws1.cell(row=r, column=4, value=int(row["audience_size"]))
        c_aud.fill = input_fill
        c_aud.number_format = "#,##0"

        c_aov = ws1.cell(row=r, column=5, value=float(row["expected_aov_brl"]))
        c_aov.fill = input_fill
        c_aov.number_format = "#,##0.00"

        c_mgn = ws1.cell(row=r, column=6, value="=$B$3")
        c_mgn.number_format = "0.0%"

        c_dsc = ws1.cell(row=r, column=7, value=float(row["discount_pct"]))
        c_dsc.fill = input_fill
        c_dsc.number_format = "0.0%"

        c_cnt = ws1.cell(row=r, column=8, value=float(row["contact_cost_per_customer_brl"]))
        c_cnt.fill = input_fill
        c_cnt.number_format = "#,##0.00"

        c_fix = ws1.cell(row=r, column=9, value=float(row["fixed_cost_brl"]))
        c_fix.fill = input_fill
        c_fix.number_format = "#,##0.00"

        c_upl = ws1.cell(row=r, column=10, value=float(row["expected_uplift_pct"]))
        c_upl.fill = input_fill
        c_upl.number_format = "0.00%"

        # Live formula outputs
        c_cost = ws1.cell(row=r, column=11, value=f"=I{r}+D{r}*H{r}")
        c_cost.number_format = "#,##0.00"

        c_contrib = ws1.cell(row=r, column=12, value=f"=E{r}*(F{r}-G{r})")
        c_contrib.number_format = "#,##0.00"

        c_ord = ws1.cell(row=r, column=13, value=f"=D{r}*J{r}")
        c_ord.number_format = "#,##0.0"

        c_rev = ws1.cell(row=r, column=14, value=f"=M{r}*E{r}")
        c_rev.number_format = "#,##0.00"

        c_disc_cost = ws1.cell(row=r, column=15, value=f"=N{r}*G{r}")
        c_disc_cost.number_format = "#,##0.00"

        c_gp = ws1.cell(row=r, column=16, value=f"=M{r}*L{r}")
        c_gp.number_format = "#,##0.00"

        c_np = ws1.cell(row=r, column=17, value=f"=P{r}-K{r}")
        c_np.number_format = "#,##0.00"

        c_roi = ws1.cell(row=r, column=18, value=f"=IF(K{r}>0,Q{r}/K{r},0)")
        c_roi.number_format = "0.0%"

        c_be = ws1.cell(row=r, column=19, value=f'=IF(L{r}>0,K{r}/(D{r}*L{r}),"N/A")')
        c_be.number_format = "0.00%"

        ws1.cell(row=r, column=20, value=str(row["notes"]))

    # Sheet 2: Segment_LTV
    ws2 = wb.create_sheet("Segment_LTV")
    ws2["A1"] = "RFM Segment Historical Revenue & Modeled LTV"
    ws2["A1"].font = title_font
    ws2["A2"] = "Modeled LTV links directly to Assumed Gross Margin (Assumptions_and_Scenarios!$B$3). COGS is not in Olist."

    headers2 = [
        "RFM Segment",
        "Customers",
        "Customer Share %",
        "Total Hist. Revenue (BRL)",
        "Avg Hist. Revenue / Cust (BRL)",
        "Avg Order Value (BRL)",
        "Avg Recency (Days)",
        "Avg Frequency",
        "Modeled Hist. LTV / Cust (BRL)",
        "Modeled Total Gross Profit (BRL)",
    ]
    for col_idx, text in enumerate(headers2, start=1):
        cell = ws2.cell(row=4, column=col_idx, value=text)
        cell.font = header_font
        cell.fill = header_fill

    for idx, row in ltv_df.reset_index(drop=True).iterrows():
        r = 5 + idx
        ws2.cell(row=r, column=1, value=row["rfm_segment"])
        c2 = ws2.cell(row=r, column=2, value=int(row["customer_count"]))
        c2.number_format = "#,##0"
        c3 = ws2.cell(row=r, column=3, value=float(row["customer_share_pct"]) / 100.0)
        c3.number_format = "0.0%"
        c4 = ws2.cell(row=r, column=4, value=float(row["total_revenue_brl"]))
        c4.number_format = "#,##0.00"
        c5 = ws2.cell(row=r, column=5, value=float(row["avg_hist_revenue_per_customer_brl"]))
        c5.number_format = "#,##0.00"
        c6 = ws2.cell(row=r, column=6, value=float(row["avg_order_value_brl"]))
        c6.number_format = "#,##0.00"
        c7 = ws2.cell(row=r, column=7, value=float(row["avg_recency_days"]))
        c7.number_format = "0.0"
        c8 = ws2.cell(row=r, column=8, value=float(row["avg_frequency"]))
        c8.number_format = "0.000"
        c9 = ws2.cell(row=r, column=9, value=f"=E{r}*Assumptions_and_Scenarios!$B$3")
        c9.number_format = "#,##0.00"
        c10 = ws2.cell(row=r, column=10, value=f"=D{r}*Assumptions_and_Scenarios!$B$3")
        c10.number_format = "#,##0.00"

    total_row = 5 + len(ltv_df)
    ws2.cell(row=total_row, column=1, value="Total").font = bold_font
    t_cust = ws2.cell(row=total_row, column=2, value=f"=SUM(B5:B{total_row - 1})")
    t_cust.font = bold_font
    t_cust.number_format = "#,##0"
    t_rev = ws2.cell(row=total_row, column=4, value=f"=SUM(D5:D{total_row - 1})")
    t_rev.font = bold_font
    t_rev.number_format = "#,##0.00"
    t_gp = ws2.cell(row=total_row, column=10, value=f"=SUM(J5:J{total_row - 1})")
    t_gp.font = bold_font
    t_gp.number_format = "#,##0.00"

    # Sheet 3: Sensitivity_Table (for row 7 = primary scenario)
    ws3 = wb.create_sheet("Sensitivity_Table")
    primary_id = str(scenarios_df.iloc[0]["scenario_id"])
    ws3["A1"] = f"Sensitivity Analysis — Scenario {primary_id} Net Profit (BRL) Across Uplift % × Gross Margin %"
    ws3["A1"].font = title_font
    ws3["A2"] = "References row 7 on Assumptions_and_Scenarios dynamically."

    c_corner = ws3.cell(row=4, column=1, value="Uplift \\ Gross Margin")
    c_corner.font = header_font
    c_corner.fill = header_fill

    for j, margin in enumerate(margin_grid):
        col_idx = 2 + j
        cell = ws3.cell(row=4, column=col_idx, value=float(margin))
        cell.font = header_font
        cell.fill = header_fill
        cell.number_format = "0.0%"

    for i, uplift in enumerate(uplift_grid):
        r = 5 + i
        u_cell = ws3.cell(row=r, column=1, value=float(uplift))
        u_cell.font = bold_font
        u_cell.number_format = "0.00%"
        for j in range(len(margin_grid)):
            col_idx = 2 + j
            col_let = get_column_letter(col_idx)
            formula = (
                f"=(Assumptions_and_Scenarios!$D$7*$A{r}*Assumptions_and_Scenarios!$E$7"
                f"*({col_let}$4-Assumptions_and_Scenarios!$G$7))"
                f"-(Assumptions_and_Scenarios!$I$7+Assumptions_and_Scenarios!$D$7*Assumptions_and_Scenarios!$H$7)"
            )
            val_cell = ws3.cell(row=r, column=col_idx, value=formula)
            val_cell.number_format = "#,##0.00"

    be_row = 5 + len(uplift_grid) + 1
    ws3.cell(row=be_row, column=1, value="Break-Even Uplift %").font = bold_font
    for j in range(len(margin_grid)):
        col_idx = 2 + j
        col_let = get_column_letter(col_idx)
        be_formula = (
            f'=IF(({col_let}$4-Assumptions_and_Scenarios!$G$7)>0,'
            f"(Assumptions_and_Scenarios!$I$7+Assumptions_and_Scenarios!$D$7*Assumptions_and_Scenarios!$H$7)"
            f"/(Assumptions_and_Scenarios!$D$7*Assumptions_and_Scenarios!$E$7"
            f'*({col_let}$4-Assumptions_and_Scenarios!$G$7)),"N/A")'
        )
        be_cell = ws3.cell(row=be_row, column=col_idx, value=be_formula)
        be_cell.font = bold_font
        be_cell.number_format = "0.00%"

    # Sheet 4: Notes_and_Limitations
    ws4 = wb.create_sheet("Notes_and_Limitations")
    ws4["A1"] = "Methodology, Assumptions & Honest Limitations"
    ws4["A1"].font = title_font
    notes = [
        "1. Modeled Scenarios ≠ Observed Facts: Audience sizes and repeat-order AOV come from Olist delivered orders; uplift, gross margin %, discount %, and contact costs are explicit scenario assumptions.",
        "2. Gross Margin Assumption: Olist does not provide product COGS. A 30% marketplace gross margin is used as a baseline assumption and parameterized via Assumptions_and_Scenarios!$B$3.",
        "3. Conservative Repeat AOV: Scenarios default to empirical 2nd+ order AOV rather than 1st-order AOV to avoid overstating incremental repeat value.",
        "4. Correlation ≠ Causation: Phase 3 logistic regression identifies correlational signals (item count, review score, category); true campaign uplift requires an A/B holdout test.",
        "5. Baseline Organic Reorders & Cannibalization: Sensitivity thresholds should be evaluated as *incremental* uplift above the baseline organic repeat rate (~2-3%), not raw gross conversion.",
    ]
    for idx, line in enumerate(notes, start=3):
        ws4.cell(row=idx, column=1, value=line)

    for ws in (ws1, ws2, ws3, ws4):
        for col in ws.columns:
            max_len = max((len(str(c.value or "")) for c in col), default=12)
            ws.column_dimensions[get_column_letter(col[0].column)].width = min(max(max_len + 3, 14), 42)

    out_file = Path(output_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out_file)
    return out_file


def _df_to_markdown(df: pd.DataFrame) -> str:
    headers = [str(c) for c in df.columns]
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for _, row in df.iterrows():
        cells = []
        for val in row:
            if pd.isna(val):
                cells.append("N/A")
            elif isinstance(val, bool):
                cells.append("Yes" if val else "No")
            elif isinstance(val, float):
                cells.append(f"{val:,.3f}" if abs(val) < 1 else f"{val:,.2f}")
            elif isinstance(val, int):
                cells.append(f"{val:,}")
            else:
                cells.append(str(val))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def render_phase4_markdown(
    ltv_df: pd.DataFrame,
    scenarios_df: pd.DataFrame,
    sensitivity_df: pd.DataFrame,
    workbook_rel_path: str,
    assumed_gross_margin_pct: float,
) -> str:
    """Render Phase 4 segment LTV and campaign ROI scenarios into Markdown."""
    scen_view = scenarios_df[
        [
            "scenario_id",
            "scenario_name",
            "audience_size",
            "expected_aov_brl",
            "discount_pct",
            "expected_uplift_pp",
            "campaign_cost_brl",
            "incremental_orders",
            "incremental_gross_profit_brl",
            "net_profit_brl",
            "roi_pct",
            "breakeven_uplift_pp",
            "is_profitable",
        ]
    ].copy()
    scen_view["discount_pct"] = (scen_view["discount_pct"] * 100.0).round(1)

    sens_pivot = sensitivity_df.pivot(
        index="uplift_pp",
        columns="gross_margin_pp",
        values="net_profit_brl",
    )
    sens_pivot.index = [f"{u:.2f}% uplift" for u in sens_pivot.index]
    sens_pivot.columns = [f"{m:.0f}% margin" for m in sens_pivot.columns]
    sens_pivot = sens_pivot.reset_index().rename(columns={"index": "Uplift \\ Margin"})

    primary_id = str(scenarios_df.iloc[0]["scenario_id"])
    by_id = {str(r["scenario_id"]): r for _, r in scenarios_df.iterrows()}
    s1 = by_id.get("S1")
    s3 = by_id.get("S3")
    s4 = by_id.get("S4")

    takeaway_1 = (
        f"1. **Low-cost CRM triggers have forgiving break-even bars:** In {s1['scenario_id']} "
        f"(`N={int(s1['audience_size']):,}`), break-even uplift is **{s1['breakeven_uplift_pp']:.2f} pp** "
        f"(at `{assumed_gross_margin_pct * 100:.0f}%` margin and `{s1['discount_pct'] * 100:.0f}%` discount)."
        if s1 is not None
        else "1. **Low-cost CRM triggers have forgiving break-even bars** when contact cost and discounts stay low."
    )
    takeaway_2 = (
        f"2. **Margin-discount spread dominates ROI:** Heavy discounting (`{s4['discount_pct'] * 100:.0f}%` in "
        f"{s4['scenario_id']}) compresses contribution per order to `R$ {s4['contribution_per_order_brl']:,.2f}`, "
        f"raising break-even uplift to **{s4['breakeven_uplift_pp']:.2f} pp**—so preventing late deliveries beats post-hoc deep discounts."
        if s4 is not None
        else "2. **Margin-discount spread dominates ROI:** Heavy discounting compresses contribution per order."
    )
    takeaway_3 = (
        f"3. **Small audiences magnify fixed overhead:** Because {s3['scenario_id']} targets only "
        f"`{int(s3['audience_size']):,}` customers, fixed setup cost (`R$ {s3['fixed_cost_brl']:,.0f}`) pushes "
        f"break-even uplift to **{s3['breakeven_uplift_pp']:.2f} pp**—requiring automated shared tooling to pay off."
        if s3 is not None
        else "3. **Small audiences magnify fixed overhead:** Fixed setup cost pushes break-even uplift higher on narrow segments."
    )

    lines = [
        "# Phase 4 Segment LTV & Campaign ROI Economics",
        "",
        "> **Modeled Scenarios ≠ Observed Facts:** Segment counts, historical revenue, and empirical 2nd+ order AOV are measured from Olist delivered orders. Gross margin % (`"
        f"{assumed_gross_margin_pct * 100:.0f}%` baseline), discount %, contact costs, and campaign uplift % are **explicit modeled assumptions** requiring live A/B holdout validation before scaling.",
        "",
        f"- **Interactive Live-Formula Simulator:** [`{workbook_rel_path}`](../{workbook_rel_path})",
        "",
        "## 1. Segment Historical Revenue & Modeled LTV",
        "",
        _df_to_markdown(
            ltv_df[
                [
                    "rfm_segment",
                    "customer_count",
                    "customer_share_pct",
                    "total_revenue_brl",
                    "avg_hist_revenue_per_customer_brl",
                    "avg_order_value_brl",
                    "modeled_hist_ltv_brl",
                    "modeled_total_gross_profit_brl",
                ]
            ]
        ),
        "",
        "## 2. Campaign ROI Scenarios (Assumed Margin = "
        f"{assumed_gross_margin_pct * 100:.0f}%)",
        "",
        _df_to_markdown(scen_view),
        "",
        f"## 3. Sensitivity Matrix — Scenario {primary_id} Net Profit (BRL)",
        "",
        _df_to_markdown(sens_pivot),
        "",
        "## 4. Break-Even Takeaways for Phase 5 Decision Memo",
        "",
        takeaway_1,
        takeaway_2,
        takeaway_3,
        "",
    ]
    return "\n".join(lines)


def run_phase4_pipeline(
    db_path: Path = DEFAULT_DB_PATH,
    report_path: Path = DEFAULT_ECONOMICS_REPORT_PATH,
    workbook_path: Path = DEFAULT_ROI_WORKBOOK_PATH,
    assumed_gross_margin_pct: float = DEFAULT_ASSUMED_GROSS_MARGIN,
) -> dict[str, Any]:
    """Compute Segment LTV, Campaign Scenarios, Sensitivity, Excel Simulator, and Markdown report."""
    db_file = Path(db_path)
    if not db_file.is_file():
        raise FileNotFoundError(f"SQLite database not found at {db_file}.")

    conn = sqlite3.connect(db_file)
    try:
        existing = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
        }
    finally:
        conn.close()

    required = set(ANALYTICS_MART_TABLES[:7])
    missing = sorted(required - existing)
    if missing:
        raise RuntimeError(
            f"Missing Phase 3 mart table(s): {', '.join(missing)}. Run `python -m src.analyze` first."
        )

    ltv_df = compute_segment_ltv(db_file, assumed_gross_margin_pct=assumed_gross_margin_pct)
    scenarios = build_default_scenarios_from_db(db_file, assumed_gross_margin_pct=assumed_gross_margin_pct)
    scenarios_df = pd.DataFrame([simulate_campaign(s) for s in scenarios])
    sensitivity_df = build_sensitivity_grid(scenarios[0])

    conn = sqlite3.connect(db_file)
    try:
        ltv_df.to_sql("mart_segment_ltv", conn, if_exists="replace", index=False)
        scenarios_df.to_sql("mart_campaign_scenarios", conn, if_exists="replace", index=False)
        sensitivity_df.to_sql("mart_roi_sensitivity", conn, if_exists="replace", index=False)
        conn.commit()
    finally:
        conn.close()

    saved_wb = export_roi_workbook(
        output_path=workbook_path,
        scenarios_df=scenarios_df,
        ltv_df=ltv_df,
        assumed_gross_margin_pct=assumed_gross_margin_pct,
    )

    markdown = render_phase4_markdown(
        ltv_df=ltv_df,
        scenarios_df=scenarios_df,
        sensitivity_df=sensitivity_df,
        workbook_rel_path="reports/campaign_roi_simulator.xlsx",
        assumed_gross_margin_pct=assumed_gross_margin_pct,
    )
    out_report = Path(report_path)
    out_report.parent.mkdir(parents=True, exist_ok=True)
    out_report.write_text(markdown, encoding="utf-8")

    return {
        "ltv_df": ltv_df,
        "scenarios_df": scenarios_df,
        "sensitivity_df": sensitivity_df,
        "workbook_path": str(saved_wb),
        "report_path": str(out_report),
    }


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for Phase 4 campaign economics."""
    parser = argparse.ArgumentParser(description="Run Phase 4 Segment LTV & Campaign ROI Simulator.")
    parser.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH)
    parser.add_argument("--out", type=Path, default=DEFAULT_ECONOMICS_REPORT_PATH)
    parser.add_argument("--workbook-out", type=Path, default=DEFAULT_ROI_WORKBOOK_PATH)
    parser.add_argument("--margin", type=float, default=DEFAULT_ASSUMED_GROSS_MARGIN)
    args = parser.parse_args(argv)

    try:
        res = run_phase4_pipeline(
            db_path=args.db_path,
            report_path=args.out,
            workbook_path=args.workbook_out,
            assumed_gross_margin_pct=args.margin,
        )
    except (FileNotFoundError, RuntimeError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print("Phase 4 modeled scenarios summary:")
    for _, row in res["scenarios_df"].iterrows():
        print(
            f"  - {row['scenario_id']} ({row['scenario_name']}): N={int(row['audience_size']):,}, "
            f"Net=R$ {row['net_profit_brl']:,.2f}, ROI={row['roi_pct']}%, "
            f"Break-even={row['breakeven_uplift_pp']} pp"
        )
    print(f"Saved Excel simulator to {res['workbook_path']}")
    print(f"Saved report to {res['report_path']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
