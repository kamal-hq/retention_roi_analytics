"""Phase 3 analytics runner: SQL marts, correlational logistic regression, churn scoring, and heatmap."""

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
import seaborn as sns
import statsmodels.api as sm
from scipy.stats import rankdata

from src.config import (
    DEFAULT_ANALYSIS_REPORT_PATH,
    DEFAULT_ANALYTICS_SQL_DIR,
    DEFAULT_DB_PATH,
    DEFAULT_HEATMAP_PATH,
    STAR_SCHEMA_TABLES,
    validate_sql_identifier,
)

SQL_ANALYTICS_TABLES: tuple[str, ...] = (
    "mart_cohort_retention",
    "mart_kpi_summary",
    "mart_rfm_customers",
    "mart_rfm_segment_summary",
    "mart_second_purchase_funnel",
    "mart_reorder_timing_buckets",
    "mart_first_order_features",
)


def run_analytics_sql(
    db_path: Path,
    analytics_dir: Path = DEFAULT_ANALYTICS_SQL_DIR,
) -> dict[str, int]:
    """Execute ordered Phase 3 SQL scripts against the star schema and return mart row counts."""
    db_file = Path(db_path)
    sql_dir = Path(analytics_dir)

    if not db_file.is_file():
        raise FileNotFoundError(f"SQLite database not found at {db_file}.")
    if not sql_dir.is_dir():
        raise FileNotFoundError(f"Analytics SQL directory not found at {sql_dir}.")

    sql_files = sorted(sql_dir.glob("*.sql"))
    if not sql_files:
        raise FileNotFoundError(f"No .sql analytics files found in {sql_dir}.")

    conn = sqlite3.connect(db_file)
    try:
        existing = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
        }
        missing = [t for t in STAR_SCHEMA_TABLES if t not in existing]
        if missing:
            raise RuntimeError(
                f"Missing star-schema table(s): {', '.join(missing)}. "
                "Run `python -m src.build_warehouse` first."
            )

        for sql_file in sql_files:
            conn.executescript(sql_file.read_text(encoding="utf-8"))

        counts: dict[str, int] = {}
        for table_name in SQL_ANALYTICS_TABLES:
            counts[table_name] = int(
                conn.execute(f"SELECT COUNT(*) FROM {validate_sql_identifier(table_name)}").fetchone()[0]
            )
        conn.commit()
    finally:
        conn.close()

    return counts


def compute_roc_auc(y_true: np.ndarray, y_score: np.ndarray) -> float:
    """Compute ROC-AUC using Mann-Whitney U rank statistic (zero external ML deps)."""
    y_arr = np.asarray(y_true, dtype=int)
    s_arr = np.asarray(y_score, dtype=float)
    n_pos = int(np.sum(y_arr == 1))
    n_neg = int(np.sum(y_arr == 0))
    if n_pos == 0 or n_neg == 0:
        return float("nan")
    ranks = rankdata(s_arr)
    auc = (np.sum(ranks[y_arr == 1]) - n_pos * (n_pos + 1) / 2.0) / (n_pos * n_neg)
    return float(auc)


def _build_design_matrix(
    df: pd.DataFrame,
    top_categories: list[str],
    medians: dict[str, float],
) -> pd.DataFrame:
    """Construct consistent design matrix for logistic regression fitting and scoring."""
    work = df.copy()
    is_late = pd.to_numeric(work["is_late_delivery"], errors="coerce").fillna(
        medians["is_late_delivery"]
    )
    review = pd.to_numeric(work["review_score"], errors="coerce").fillna(
        medians["review_score"]
    )
    rev = pd.to_numeric(work["first_order_revenue_brl"], errors="coerce").fillna(
        medians["first_order_revenue_brl"]
    )
    items = pd.to_numeric(work["first_order_item_count"], errors="coerce").fillna(
        medians["first_order_item_count"]
    )
    exposure = pd.to_numeric(work["exposure_days"], errors="coerce").fillna(
        medians["exposure_days"]
    )

    X = pd.DataFrame(
        {
            "const": 1.0,
            "is_late_delivery": is_late.astype(float),
            "review_score": review.astype(float),
            "log_first_order_revenue": np.log1p(rev.clip(lower=0.0)),
            "first_order_item_count": items.astype(float),
            "exposure_months": (exposure / 30.0).clip(lower=0.0),
        },
        index=work.index,
    )

    cats = work["first_category_en"].fillna("unknown").astype(str)
    for cat in top_categories:
        X[f"cat_{cat}"] = (cats == cat).astype(float)

    return X


def fit_repeat_driver_logit(
    df: pd.DataFrame,
    top_n_categories: int = 8,
) -> dict[str, Any]:
    """Fit a strictly correlational logistic regression predicting repeat delivered purchase."""
    clean = df[
        df["delivery_delay_days"].notna()
        & df["review_score"].notna()
        & (pd.to_numeric(df["first_order_revenue_brl"], errors="coerce") > 0)
    ].copy()

    if clean.empty or clean["is_repeat_delivered"].nunique() < 2:
        raise ValueError("Cannot fit logistic regression without both repeat and non-repeat cases.")

    medians = {
        "is_late_delivery": float(clean["is_late_delivery"].median()),
        "review_score": float(clean["review_score"].median()),
        "first_order_revenue_brl": float(clean["first_order_revenue_brl"].median()),
        "first_order_item_count": float(clean["first_order_item_count"].median()),
        "exposure_days": float(clean["exposure_days"].median()),
    }

    top_categories: list[str] = []
    if len(clean) >= 200 and "first_category_en" in clean.columns:
        cat_stats = (
            clean.groupby("first_category_en")["is_repeat_delivered"]
            .agg(total="count", repeats="sum")
            .sort_values("total", ascending=False)
        )
        eligible_cats = cat_stats[
            (cat_stats["total"] >= 20)
            & (cat_stats["repeats"] >= 1)
            & ((cat_stats["total"] - cat_stats["repeats"]) >= 1)
        ]
        top_categories = [str(c) for c in eligible_cats.head(top_n_categories).index]

    X = _build_design_matrix(clean, top_categories=top_categories, medians=medians)
    # Drop zero-variance predictors (other than intercept) to avoid collinearity on small/uniform fixtures
    non_const_cols = [c for c in X.columns if c == "const" or X[c].nunique(dropna=False) > 1]
    X = X[non_const_cols]
    y = clean["is_repeat_delivered"].astype(int)

    regularized = False
    try:
        model = sm.Logit(y, X).fit(disp=False, maxiter=100)
        converged = bool(getattr(model, "mle_retvals", {}).get("converged", True))
    except Exception:
        model = sm.Logit(y, X).fit_regularized(disp=False, alpha=0.1, maxiter=200)
        regularized = True
        converged = True

    y_pred = np.asarray(model.predict(X), dtype=float)
    roc_auc = compute_roc_auc(y.to_numpy(), y_pred)
    pseudo_r2 = float(getattr(model, "prsquared", float("nan")))

    params = model.params
    if not regularized:
        conf = model.conf_int()
        pvals = model.pvalues
    else:
        conf = pd.DataFrame({0: params, 1: params}, index=params.index)
        pvals = pd.Series(np.nan, index=params.index)

    coef_rows: list[dict[str, Any]] = []
    for feat in params.index:
        if feat == "const":
            continue
        coef_val = float(params[feat])
        ci_low = float(np.exp(conf.loc[feat, 0]))
        ci_high = float(np.exp(conf.loc[feat, 1]))
        pval = float(pvals[feat]) if pd.notna(pvals[feat]) else float("nan")
        coef_rows.append(
            {
                "feature": feat,
                "coef": round(coef_val, 4),
                "odds_ratio": round(float(np.exp(coef_val)), 4),
                "ci_low": round(ci_low, 4),
                "ci_high": round(ci_high, 4),
                "p_value": round(pval, 6) if not np.isnan(pval) else None,
                "significant_05": bool(pval < 0.05) if not np.isnan(pval) else False,
            }
        )

    return {
        "n_obs": int(len(clean)),
        "n_repeats": int(y.sum()),
        "base_rate_pct": round(100.0 * float(y.mean()), 3),
        "pseudo_r2": round(pseudo_r2, 4) if not np.isnan(pseudo_r2) else None,
        "roc_auc": round(roc_auc, 4) if not np.isnan(roc_auc) else None,
        "converged": converged,
        "regularized": regularized,
        "top_categories": top_categories,
        "medians": medians,
        "feature_columns": list(X.columns),
        "coefficients": pd.DataFrame(coef_rows),
        "model": model,
    }


def score_churn_risk(
    db_path: Path,
    model_result: dict[str, Any],
) -> pd.DataFrame:
    """Score every delivered customer's churn risk (0-100) and persist `mart_customer_churn_risk`."""
    conn = sqlite3.connect(db_path)
    try:
        df = pd.read_sql_query(
            """
            SELECT
                f.customer_unique_id,
                f.is_late_delivery,
                f.review_score,
                f.first_order_revenue_brl,
                f.first_order_item_count,
                f.exposure_days,
                f.first_category_en,
                r.recency_days,
                r.frequency,
                r.monetary_brl,
                r.rfm_segment
            FROM mart_first_order_features f
            JOIN mart_rfm_customers r
                ON f.customer_unique_id = r.customer_unique_id
            """,
            conn,
        )

        X_all = _build_design_matrix(
            df,
            top_categories=model_result["top_categories"],
            medians=model_result["medians"],
        )
        p_repeat = np.clip(np.asarray(model_result["model"].predict(X_all), dtype=float), 0.0, 1.0)
        imputed_flag = (df["is_late_delivery"].isna() | df["review_score"].isna()).astype(int)

        non_repeat_prob = 1.0 - p_repeat
        recency_decay = np.clip(df["recency_days"].to_numpy(dtype=float) / 180.0, 0.0, 1.0)
        repeat_buffer = np.where(df["frequency"].to_numpy(dtype=int) >= 2, -15.0, 0.0)
        churn_score = np.clip(
            np.round(100.0 * (0.5 * non_repeat_prob + 0.5 * recency_decay) + repeat_buffer, 1),
            0.0,
            100.0,
        )

        tier = pd.cut(
            churn_score,
            bins=[-0.1, 49.9999, 69.9999, 84.9999, 100.1],
            labels=["Low", "Medium", "High", "Very High"],
        ).astype(str)

        out_df = pd.DataFrame(
            {
                "customer_unique_id": df["customer_unique_id"],
                "p_repeat_model": np.round(p_repeat, 6),
                "recency_days": df["recency_days"],
                "frequency": df["frequency"],
                "monetary_brl": df["monetary_brl"],
                "rfm_segment": df["rfm_segment"],
                "churn_risk_score": churn_score,
                "churn_risk_tier": tier,
                "imputed_features_flag": imputed_flag,
            }
        )
        out_df.to_sql("mart_customer_churn_risk", conn, if_exists="replace", index=False)
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_mart_churn_tier "
            "ON mart_customer_churn_risk(churn_risk_tier);"
        )
        conn.commit()

        summary = pd.read_sql_query(
            """
            SELECT
                churn_risk_tier,
                COUNT(*) AS customer_count,
                ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM mart_customer_churn_risk), 2) AS customer_share_pct,
                ROUND(SUM(monetary_brl), 2) AS total_revenue_brl,
                ROUND(AVG(churn_risk_score), 1) AS avg_churn_score,
                ROUND(100.0 * AVG(CASE WHEN frequency >= 2 THEN 1.0 ELSE 0.0 END), 2) AS repeat_rate_pct
            FROM mart_customer_churn_risk
            GROUP BY churn_risk_tier
            ORDER BY avg_churn_score ASC
            """,
            conn,
        )
    finally:
        conn.close()

    return summary


def plot_cohort_heatmap(db_path: Path, output_path: Path) -> Path:
    """Render a M+1..M+12 cohort retention heatmap PNG from `mart_cohort_retention`."""
    conn = sqlite3.connect(db_path)
    try:
        cohort_df = pd.read_sql_query(
            """
            SELECT cohort_month, month_offset, cohort_size, retention_rate_pct
            FROM mart_cohort_retention
            WHERE month_offset BETWEEN 1 AND 12
            ORDER BY cohort_month, month_offset
            """,
            conn,
        )
    finally:
        conn.close()

    if cohort_df.empty:
        raise ValueError("No cohort rows found for month_offset 1..12 to plot heatmap.")

    large_cohorts = cohort_df[cohort_df["cohort_size"] >= 100]
    plot_df = large_cohorts if not large_cohorts.empty else cohort_df
    plot_df = plot_df.copy()
    plot_df["cohort_label"] = plot_df.apply(
        lambda r: f"{r['cohort_month']} (n={int(r['cohort_size']):,})",
        axis=1,
    )

    pivot = plot_df.pivot(
        index="cohort_label",
        columns="month_offset",
        values="retention_rate_pct",
    )
    pivot = pivot.sort_index()
    pivot.columns = [f"M+{int(c)}" for c in pivot.columns]

    out_file = Path(output_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)

    fig_height = max(4.5, 0.42 * len(pivot) + 1.8)
    fig, ax = plt.subplots(figsize=(11, fig_height))
    sns.heatmap(
        pivot,
        annot=True,
        fmt=".2f",
        cmap="YlGnBu",
        linewidths=0.5,
        cbar_kws={"label": "Retention Rate (%)"},
        ax=ax,
    )
    ax.set_title("Monthly Acquisition Cohort Retention (Months M+1 to M+12, Delivered Orders)")
    ax.set_xlabel("Months After First Delivered Order")
    ax.set_ylabel("Acquisition Cohort (Delivered Customers)")
    plt.tight_layout()
    fig.savefig(out_file, dpi=150)
    plt.close(fig)

    return out_file


def _df_to_markdown_table(df: pd.DataFrame) -> str:
    """Format a DataFrame as a clean GitHub-flavored Markdown table without extra deps."""
    headers = [str(c) for c in df.columns]
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for _, row in df.iterrows():
        cells = []
        for val in row:
            if pd.isna(val):
                cells.append("—")
            elif isinstance(val, float):
                cells.append(f"{val:,.4f}" if abs(val) < 1 else f"{val:,.2f}")
            elif isinstance(val, int):
                cells.append(f"{val:,}")
            else:
                cells.append(str(val))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def render_phase3_markdown(
    kpi_df: pd.DataFrame,
    rfm_summary_df: pd.DataFrame,
    funnel_df: pd.DataFrame,
    timing_df: pd.DataFrame,
    model_result: dict[str, Any],
    churn_summary_df: pd.DataFrame,
    heatmap_rel_path: str,
) -> str:
    """Render the complete Phase 3 analysis findings into Markdown."""
    k = kpi_df.iloc[0]
    lines = [
        "# Phase 3 Retention, RFM & Repeat-Purchase Driver Analysis",
        "",
        "## 1. Executive KPI Summary (Delivered Orders Scope)",
        "",
        f"- **Delivered Orders:** {int(k['delivered_orders']):,}",
        f"- **Delivered Unique Customers (`customer_unique_id`):** {int(k['delivered_unique_customers']):,}",
        f"- **Repeat Delivered Customers (>=2 orders):** {int(k['repeat_customers_delivered']):,} (**{float(k['repeat_purchase_rate_pct']):.2f}%**)",
        f"- **Right-Censored 90-Day Eligible Customers** (1st order <= `{k['cohort_90d_cutoff_date']}`): {int(k['eligible_90d_customers']):,}",
        f"  - **Retained within 90 Days (incl. same-day):** {int(k['retained_90d_incl_same_day']):,} (**{float(k['retention_90d_incl_same_day_pct']):.2f}%**)",
        f"  - **Retained within 90 Days (strictly > 0 days):** {int(k['retained_90d_strict_gt0']):,} (**{float(k['retention_90d_strict_gt0_pct']):.2f}%**)",
        f"- **Same-Day / <24h Repeat Buyers:** {int(k['repeat_within_24h_customers']):,} "
        f"({100.0 * float(k['repeat_within_24h_customers']) / max(float(k['repeat_customers_delivered']), 1.0):.1f}% of repeat customers — likely multi-seller/split checkouts)",
        f"- **Delivered Item Revenue (ex-freight):** R$ {float(k['delivered_item_revenue_brl']):,.2f}",
        f"- **Average Revenue per Delivered Customer:** R$ {float(k['revenue_per_customer_brl']):,.2f}",
        "",
        "## 2. Cohort Retention Heatmap",
        "",
        f"Generated cohort retention matrix (Months M+1 to M+12) saved at `{heatmap_rel_path}`.",
        "",
        f"![Cohort Retention Heatmap](../{heatmap_rel_path})",
        "",
        "## 3. RFM Segmentation Summary",
        "",
        "> **Method Note:** Because ~97% of delivered customers placed exactly 1 order, Frequency uses business tiers (`F=1`, `F=2`, `F=3+`) while Recency and Monetary use `NTILE(5)`.",
        "",
        _df_to_markdown_table(rfm_summary_df),
        "",
        "## 4. Second-Purchase Funnel & Reorder Timing",
        "",
        "### Lifecycle Funnel",
        "",
        _df_to_markdown_table(funnel_df),
        "",
        "### Time Between 1st and 2nd Delivered Order (Repeat Customers)",
        "",
        _df_to_markdown_table(timing_df),
        "",
        "## 5. Repeat-Purchase Drivers (Logistic Regression)",
        "",
        "> **Correlation ≠ Causation:** The logistic regression estimates observational associations with repeat purchase while controlling for observation exposure time (`exposure_months`). These odds ratios do **not** prove causal treatment effects.",
        "",
        f"- **Model Sample (complete delay & review cases):** {model_result['n_obs']:,} customers ({model_result['n_repeats']:,} repeats; {model_result['base_rate_pct']:.3f}%)",
        f"- **McFadden Pseudo-R²:** {model_result['pseudo_r2']} | **In-Sample ROC-AUC:** {model_result['roc_auc']} | **Converged:** {model_result['converged']}",
        "",
        _df_to_markdown_table(model_result["coefficients"]),
        "",
        "## 6. Churn-Risk Tiers",
        "",
        _df_to_markdown_table(churn_summary_df),
        "",
    ]
    return "\n".join(lines)


def run_phase3_pipeline(
    db_path: Path = DEFAULT_DB_PATH,
    analytics_dir: Path = DEFAULT_ANALYTICS_SQL_DIR,
    report_path: Path = DEFAULT_ANALYSIS_REPORT_PATH,
    heatmap_path: Path = DEFAULT_HEATMAP_PATH,
) -> dict[str, Any]:
    """Execute full Phase 3 SQL marts, logistic regression, churn scoring, heatmap, and report."""
    mart_counts = run_analytics_sql(db_path, analytics_dir=analytics_dir)

    conn = sqlite3.connect(db_path)
    try:
        features_df = pd.read_sql_query("SELECT * FROM mart_first_order_features", conn)
        kpi_df = pd.read_sql_query("SELECT * FROM mart_kpi_summary", conn)
        rfm_summary_df = pd.read_sql_query("SELECT * FROM mart_rfm_segment_summary", conn)
        funnel_df = pd.read_sql_query("SELECT * FROM mart_second_purchase_funnel", conn)
        timing_df = pd.read_sql_query("SELECT * FROM mart_reorder_timing_buckets", conn)
    finally:
        conn.close()

    model_result = fit_repeat_driver_logit(features_df)
    churn_summary_df = score_churn_risk(db_path, model_result)
    saved_heatmap = plot_cohort_heatmap(db_path, heatmap_path)

    rel_heatmap = "reports/figures/cohort_retention_heatmap.png"
    markdown = render_phase3_markdown(
        kpi_df=kpi_df,
        rfm_summary_df=rfm_summary_df,
        funnel_df=funnel_df,
        timing_df=timing_df,
        model_result=model_result,
        churn_summary_df=churn_summary_df,
        heatmap_rel_path=rel_heatmap,
    )

    out_report = Path(report_path)
    out_report.parent.mkdir(parents=True, exist_ok=True)
    out_report.write_text(markdown, encoding="utf-8")

    return {
        "mart_counts": mart_counts,
        "model_result": model_result,
        "churn_summary": churn_summary_df,
        "heatmap_path": str(saved_heatmap),
        "report_path": str(out_report),
    }


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for Phase 3 analytics."""
    parser = argparse.ArgumentParser(description="Run Phase 3 SQL marts, logit drivers, churn score, and heatmap.")
    parser.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH)
    parser.add_argument("--analytics-dir", type=Path, default=DEFAULT_ANALYTICS_SQL_DIR)
    parser.add_argument("--out", type=Path, default=DEFAULT_ANALYSIS_REPORT_PATH)
    parser.add_argument("--heatmap-out", type=Path, default=DEFAULT_HEATMAP_PATH)
    args = parser.parse_args(argv)

    try:
        res = run_phase3_pipeline(
            db_path=args.db_path,
            analytics_dir=args.analytics_dir,
            report_path=args.out,
            heatmap_path=args.heatmap_out,
        )
    except (FileNotFoundError, RuntimeError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print("Phase 3 SQL marts built:")
    for name, cnt in res["mart_counts"].items():
        print(f"  - {name}: {cnt:,} rows")
    mr = res["model_result"]
    print(
        f"Logistic regression: n={mr['n_obs']:,}, repeats={mr['n_repeats']:,}, "
        f"Pseudo-R2={mr['pseudo_r2']}, ROC-AUC={mr['roc_auc']}"
    )
    print(f"Saved heatmap to {res['heatmap_path']}")
    print(f"Saved report to {res['report_path']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
