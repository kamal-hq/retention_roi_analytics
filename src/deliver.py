"""Phase 5 delivery runner: Power BI CSV exports and 3-page executive companion charts."""

from __future__ import annotations

import argparse
import sqlite3
import sys
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.analyze import fit_repeat_driver_logit
from src.config import (
    ANALYTICS_MART_TABLES,
    DEFAULT_DB_PATH,
    DEFAULT_FIGURES_DIR,
    DEFAULT_PBI_EXPORT_DIR,
    ECONOMICS_MART_TABLES,
    validate_sql_identifier,
)

EXPORT_MART_TABLES: tuple[str, ...] = (
    "mart_kpi_summary",
    "mart_cohort_retention",
    "mart_rfm_segment_summary",
    "mart_second_purchase_funnel",
    "mart_reorder_timing_buckets",
    "mart_customer_churn_risk",
    "mart_segment_ltv",
    "mart_campaign_scenarios",
    "mart_roi_sensitivity",
)


def export_powerbi_csvs(
    db_path: Path,
    export_dir: Path = DEFAULT_PBI_EXPORT_DIR,
) -> dict[str, int]:
    """Export analytical and economics marts to CSV files for Power BI Desktop."""
    db_file = Path(db_path)
    out_dir = Path(export_dir)
    if not db_file.is_file():
        raise FileNotFoundError(f"SQLite database not found at {db_file}.")

    out_dir.mkdir(parents=True, exist_ok=True)
    counts: dict[str, int] = {}

    conn = sqlite3.connect(db_file)
    try:
        existing = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
        }
        required = set(ANALYTICS_MART_TABLES) | set(ECONOMICS_MART_TABLES)
        missing = sorted(required - existing)
        if missing:
            raise RuntimeError(
                f"Missing required mart table(s): {', '.join(missing)}. "
                "Run `python -m src.analyze` and `python -m src.economics` first."
            )

        for table_name in EXPORT_MART_TABLES:
            df = pd.read_sql_query(f"SELECT * FROM {validate_sql_identifier(table_name)}", conn)
            csv_path = out_dir / f"{table_name}.csv"
            df.to_csv(csv_path, index=False)
            counts[csv_path.name] = int(len(df))

        cat_df = pd.read_sql_query(
            """
            SELECT
                first_category_en,
                COUNT(*) AS customer_count,
                SUM(is_repeat_delivered) AS repeat_customers,
                ROUND(100.0 * AVG(is_repeat_delivered), 3) AS repeat_rate_pct,
                ROUND(AVG(first_order_revenue_brl), 2) AS avg_first_order_revenue_brl,
                ROUND(SUM(first_order_revenue_brl), 2) AS total_first_order_revenue_brl
            FROM mart_first_order_features
            GROUP BY first_category_en
            ORDER BY customer_count DESC
            """,
            conn,
        )
        cat_path = out_dir / "mart_category_repeat_rates.csv"
        cat_df.to_csv(cat_path, index=False)
        counts[cat_path.name] = int(len(cat_df))

        conn.execute("DROP TABLE IF EXISTS mart_churn_risk_summary;")
        conn.execute(
            """
            CREATE TABLE mart_churn_risk_summary AS
            SELECT
                churn_risk_tier,
                rfm_segment,
                COUNT(*) AS customer_count,
                ROUND(SUM(monetary_brl), 2) AS total_monetary_brl,
                ROUND(AVG(churn_risk_score), 4) AS avg_churn_risk_score
            FROM mart_customer_churn_risk
            GROUP BY churn_risk_tier, rfm_segment;
            """
        )
        conn.commit()

        churn_summary_df = pd.read_sql_query(
            f"SELECT * FROM {validate_sql_identifier('mart_churn_risk_summary')} ORDER BY churn_risk_tier, rfm_segment",
            conn,
        )
        churn_summary_path = out_dir / "mart_churn_risk_summary.csv"
        churn_summary_df.to_csv(churn_summary_path, index=False)
        counts[churn_summary_path.name] = int(len(churn_summary_df))
    finally:
        conn.close()

    return counts


def _plot_page1_problem(conn: sqlite3.Connection, out_path: Path) -> Path:
    timing_df = pd.read_sql_query(
        "SELECT * FROM mart_reorder_timing_buckets ORDER BY bucket_order", conn
    )
    cohort_df = pd.read_sql_query(
        """
        SELECT cohort_month, month_offset, cohort_size, retention_rate_pct
        FROM mart_cohort_retention
        WHERE month_offset BETWEEN 1 AND 6
        ORDER BY cohort_month, month_offset
        """,
        conn,
    )

    fig, axes = plt.subplots(1, 2, figsize=(13, 5))

    # Left: Reorder timing buckets + cumulative share
    ax1 = axes[0]
    if not timing_df.empty:
        x = np.arange(len(timing_df))
        ax1.bar(x, timing_df["customer_count"], color="#2B5B84", alpha=0.88)
        ax1.set_xticks(x)
        ax1.set_xticklabels(timing_df["timing_bucket"], rotation=22, ha="right", fontsize=8.5)
        ax1.set_ylabel("Repeat Customers")
        ax1.set_title("Time to 2nd Delivered Order (Repeat Buyers)")

        ax1_twin = ax1.twinx()
        ax1_twin.plot(
            x,
            timing_df["cumulative_share_pct"],
            color="#D95F02",
            marker="o",
            linewidth=2,
        )
        ax1_twin.set_ylabel("Cumulative Share (%)", color="#D95F02")
        ax1_twin.set_ylim(0, 108)
        for xi, cnt, pct in zip(
            x, timing_df["customer_count"], timing_df["cumulative_share_pct"]
        ):
            ax1.text(xi, cnt, f"{int(cnt):,}", ha="center", va="bottom", fontsize=8)
            ax1_twin.text(xi, pct + 2.5, f"{pct:.1f}%", ha="center", fontsize=8, color="#D95F02")

    # Right: Average M+1..M+6 cohort retention curve
    ax2 = axes[1]
    if not cohort_df.empty:
        large = cohort_df[cohort_df["cohort_size"] >= 100]
        use_df = large if not large.empty else cohort_df
        curve = (
            use_df.groupby("month_offset", as_index=False)["retention_rate_pct"]
            .mean()
            .sort_values("month_offset")
        )
        ax2.plot(
            curve["month_offset"],
            curve["retention_rate_pct"],
            marker="o",
            color="#1B7837",
            linewidth=2.2,
        )
        for _, row in curve.iterrows():
            ax2.text(
                row["month_offset"],
                row["retention_rate_pct"],
                f"{row['retention_rate_pct']:.2f}%",
                ha="center",
                va="bottom",
                fontsize=8.5,
            )
        ax2.set_xticks(curve["month_offset"])
        ax2.set_xticklabels([f"M+{int(m)}" for m in curve["month_offset"]])
        ax2.set_ylabel("Mean Cohort Retention (%)")
        ax2.set_xlabel("Months After First Delivered Order")
        ax2.set_title("Post-Acquisition Retention Decay (M+1 to M+6)")
        ax2.grid(axis="y", linestyle="--", alpha=0.4)

    fig.suptitle("Page 1 — The Problem: Post-Purchase Retention Drop-Off & <24h Split Orders", fontweight="bold")
    plt.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    return out_path


def _plot_page2_drivers(conn: sqlite3.Connection, out_path: Path) -> Path:
    funnel_df = pd.read_sql_query(
        "SELECT * FROM mart_second_purchase_funnel ORDER BY stage_order", conn
    )
    features_df = pd.read_sql_query("SELECT * FROM mart_first_order_features", conn)
    logit_res = fit_repeat_driver_logit(features_df)
    coef_df = logit_res["coefficients"].copy()

    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.2))

    # Left: Lifecycle funnel
    ax1 = axes[0]
    f_plot = funnel_df.sort_values("stage_order", ascending=False)
    y_pos = np.arange(len(f_plot))
    ax1.barh(y_pos, f_plot["customer_count"], color="#3B6E8C")
    ax1.set_yticks(y_pos)
    ax1.set_yticklabels(f_plot["stage_name"], fontsize=8.5)
    ax1.set_xlabel("Unique Customers")
    ax1.set_title("Second-Purchase Lifecycle Funnel")
    max_x = max(float(f_plot["customer_count"].max()), 1.0)
    ax1.set_xlim(0, max_x * 1.24)
    for yi, cnt, pct in zip(
        y_pos, f_plot["customer_count"], f_plot["pct_of_all_customers"]
    ):
        ax1.text(cnt + max_x * 0.015, yi, f"{int(cnt):,} ({pct:.1f}%)", va="center", fontsize=8)

    # Right: Logistic regression odds ratios with 95% CIs
    ax2 = axes[1]
    coef_plot = coef_df.sort_values("odds_ratio", ascending=True)
    y_c = np.arange(len(coef_plot))
    ors = coef_plot["odds_ratio"].to_numpy(dtype=float)
    err_low = np.maximum(ors - coef_plot["ci_low"].to_numpy(dtype=float), 0.0)
    err_high = np.maximum(coef_plot["ci_high"].to_numpy(dtype=float) - ors, 0.0)
    colors = ["#1B7837" if sig else "#7F7F7F" for sig in coef_plot["significant_05"]]

    ax2.axvline(1.0, color="#B2182B", linestyle="--", linewidth=1.2)
    ax2.errorbar(
        ors,
        y_c,
        xerr=[err_low, err_high],
        fmt="none",
        ecolor="#4D4D4D",
        elinewidth=1.3,
        capsize=3,
    )
    ax2.scatter(ors, y_c, c=colors, s=45, zorder=3)
    ax2.set_yticks(y_c)
    ax2.set_yticklabels(coef_plot["feature"], fontsize=8.5)
    ax2.set_xlabel("Odds Ratio (95% CI; >1 = Higher Repeat Odds)")
    ax2.set_title("Repeat-Purchase Drivers (Correlation ≠ Causation)")
    ax2.grid(axis="x", linestyle="--", alpha=0.4)

    fig.suptitle(
        "Page 2 — Why Customers Leave: Funnel Drop-Off & Observational Drivers",
        fontweight="bold",
    )
    plt.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    return out_path


def _plot_page3_roi(conn: sqlite3.Connection, out_path: Path) -> Path:
    ltv_df = pd.read_sql_query(
        "SELECT * FROM mart_segment_ltv ORDER BY total_revenue_brl ASC", conn
    )
    scen_df = pd.read_sql_query("SELECT * FROM mart_campaign_scenarios", conn)

    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.2))

    # Left: RFM Segment Historical Revenue vs Modeled Gross Profit
    ax1 = axes[0]
    y_s = np.arange(len(ltv_df))
    ax1.barh(
        y_s + 0.18,
        ltv_df["total_revenue_brl"] / 1e6 if ltv_df["total_revenue_brl"].max() >= 1e5 else ltv_df["total_revenue_brl"],
        height=0.35,
        label="Hist. Revenue",
        color="#2B5B84",
    )
    ax1.barh(
        y_s - 0.18,
        ltv_df["modeled_total_gross_profit_brl"] / 1e6 if ltv_df["total_revenue_brl"].max() >= 1e5 else ltv_df["modeled_total_gross_profit_brl"],
        height=0.35,
        label="Modeled Gross Profit (30% Margin)",
        color="#66C2A5",
    )
    ax1.set_yticks(y_s)
    ax1.set_yticklabels(ltv_df["rfm_segment"], fontsize=8.5)
    ax1.set_xlabel("BRL (Millions)" if ltv_df["total_revenue_brl"].max() >= 1e5 else "BRL")
    ax1.set_title("Segment Value & Modeled LTV Pool")
    ax1.legend(loc="lower right", fontsize=8)

    # Right: Campaign Scenarios Net Profit & Break-Even Uplift
    ax2 = axes[1]
    scen_plot = scen_df.iloc[::-1].reset_index(drop=True)
    y_c = np.arange(len(scen_plot))
    bar_colors = ["#1B7837" if bool(p) else "#B2182B" for p in scen_plot["is_profitable"]]
    ax2.axvline(0.0, color="#333333", linewidth=1.0)
    ax2.barh(y_c, scen_plot["net_profit_brl"], color=bar_colors)
    ax2.set_yticks(y_c)
    ax2.set_yticklabels(
        [f"{r['scenario_id']}: {r['scenario_name']}" for _, r in scen_plot.iterrows()],
        fontsize=8.5,
    )
    ax2.set_xlabel("Modeled Net Profit (BRL)")
    ax2.set_title("Campaign ROI Scenarios (Modeled ≠ Observed Facts)")
    min_x = min(float(scen_plot["net_profit_brl"].min()), 0.0)
    max_x = max(float(scen_plot["net_profit_brl"].max()), 0.0)
    span = max(max_x - min_x, 100.0)
    ax2.set_xlim(min_x - span * 0.28, max_x + span * 0.35)
    for yi, (_, r) in enumerate(scen_plot.iterrows()):
        np_val = float(r["net_profit_brl"])
        be_str = f"BE={r['breakeven_uplift_pp']:.2f}pp" if pd.notna(r["breakeven_uplift_pp"]) else "BE=N/A"
        label = f"R$ {np_val:,.0f} ({r['roi_pct']:.0f}% ROI | {be_str})"
        ha = "left" if np_val >= 0 else "right"
        offset = span * 0.02 if np_val >= 0 else -span * 0.02
        ax2.text(np_val + offset, yi, label, va="center", ha=ha, fontsize=7.8)

    fig.suptitle(
        "Page 3 — What to Do & What It Is Worth: Segment LTV & Modeled Campaign ROI",
        fontweight="bold",
    )
    plt.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    return out_path


def generate_executive_charts(
    db_path: Path,
    figures_dir: Path = DEFAULT_FIGURES_DIR,
) -> list[Path]:
    """Generate the 3 executive PNG figures corresponding to the 3 Power BI pages."""
    fig_dir = Path(figures_dir)
    fig_dir.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        paths = [
            _plot_page1_problem(conn, fig_dir / "page1_cohort_retention_and_timing.png"),
            _plot_page2_drivers(conn, fig_dir / "page2_funnel_and_drivers.png"),
            _plot_page3_roi(conn, fig_dir / "page3_rfm_ltv_and_roi.png"),
        ]
    finally:
        conn.close()

    return paths


def run_phase5_deliverables(
    db_path: Path = DEFAULT_DB_PATH,
    export_dir: Path = DEFAULT_PBI_EXPORT_DIR,
    figures_dir: Path = DEFAULT_FIGURES_DIR,
) -> dict[str, Any]:
    """Run Power BI CSV export and executive chart generation."""
    export_counts = export_powerbi_csvs(db_path, export_dir=export_dir)
    chart_paths = generate_executive_charts(db_path, figures_dir=figures_dir)
    return {
        "export_counts": export_counts,
        "chart_paths": [str(p) for p in chart_paths],
    }


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for Phase 5 deliverables."""
    parser = argparse.ArgumentParser(description="Export Power BI CSVs and render executive charts.")
    parser.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH)
    parser.add_argument("--export-dir", type=Path, default=DEFAULT_PBI_EXPORT_DIR)
    parser.add_argument("--figures-dir", type=Path, default=DEFAULT_FIGURES_DIR)
    args = parser.parse_args(argv)

    try:
        res = run_phase5_deliverables(
            db_path=args.db_path,
            export_dir=args.export_dir,
            figures_dir=args.figures_dir,
        )
    except (FileNotFoundError, RuntimeError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(f"Exported {len(res['export_counts'])} Power BI CSV(s) to {args.export_dir}:")
    for fname, cnt in res["export_counts"].items():
        print(f"  - {fname}: {cnt:,} rows")
    print("Generated executive figures:")
    for cpath in res["chart_paths"]:
        print(f"  - {cpath}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
