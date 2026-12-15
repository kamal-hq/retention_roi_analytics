# Power BI 3-Page Dashboard Blueprint

This specification defines the 3-page Power BI Desktop dashboard (`.pbix`) backed by the pre-aggregated SQLite analytics & economics marts exported by `python -m src.deliver`.

Companion static figures matching all three pages are saved in `reports/figures/`:
- `reports/figures/page1_cohort_retention_and_timing.png`
- `reports/figures/cohort_retention_heatmap.png`
- `reports/figures/page2_funnel_and_drivers.png`
- `reports/figures/page3_rfm_ltv_and_roi.png`

---

## 1. Data Loading Instructions (Power BI Desktop)
1. Run `python -m src.deliver` from the repository root to populate `dashboard/exports/` with 10 clean CSV files (`gitignored` due to the 93k-row customer table).
2. Open Power BI Desktop → **Get Data → Text/CSV** and import the 10 files from `dashboard/exports/`:
   - `mart_kpi_summary.csv`
   - `mart_cohort_retention.csv`
   - `mart_rfm_segment_summary.csv`
   - `mart_second_purchase_funnel.csv`
   - `mart_reorder_timing_buckets.csv`
   - `mart_customer_churn_risk.csv`
   - `mart_segment_ltv.csv`
   - `mart_campaign_scenarios.csv`
   - `mart_roi_sensitivity.csv`
   - `mart_category_repeat_rates.csv`
3. **Model Relationships:**
   - `mart_rfm_segment_summary[rfm_segment]` (`1`) → (`*`) `mart_customer_churn_risk[rfm_segment]`
   - `mart_rfm_segment_summary[rfm_segment]` (`1`) ↔ (`1`) `mart_segment_ltv[rfm_segment]`

---

## 2. Core DAX Measures
```dax
Repeat Purchase Rate % = MAX(mart_kpi_summary[repeat_purchase_rate_pct]) / 100
90-Day Retention (Incl. Same-Day) % = MAX(mart_kpi_summary[retention_90d_incl_same_day_pct]) / 100
90-Day Retention (Strict >0d) % = MAX(mart_kpi_summary[retention_90d_strict_gt0_pct]) / 100
Delivered Item Revenue = SUM(mart_rfm_segment_summary[total_revenue_brl])
Modeled Gross Profit (30%) = SUM(mart_segment_ltv[modeled_total_gross_profit_brl])
```

---

## 3. Page-by-Page Layout

### Page 1 — The Problem (*Where Do We Lose Customers?*)
- **Top KPI Cards (4):**
  1. Delivered Customers (`93,358`)
  2. Repeat-Purchase Rate (`3.00%`)
  3. Right-Censored 90-Day Retention (`2.28%` incl. same-day / `1.99%` strict `>0d`)
  4. Same-Day / `<24h` Split-Order Share (`30.45%` of repeat buyers)
- **Visual 1 (Matrix with Conditional Formatting):** `mart_cohort_retention` — Rows: `cohort_month` (filter `cohort_size >= 100`), Columns: `month_offset` (`1..12`), Values: `retention_rate_pct`.
- **Visual 2 (Line + Clustered Column Chart):** `mart_reorder_timing_buckets` — Bars: `customer_count`, Line: `cumulative_share_pct` by `timing_bucket` (`bucket_order`).

### Page 2 — Why Customers Leave (*Funnel, Drivers & Churn Risk*)
- **Visual 1 (Funnel Chart):** `mart_second_purchase_funnel` — Category: `stage_name` (sorted by `stage_order`), Values: `customer_count`.
- **Visual 2 (Clustered Bar Chart):** `mart_category_repeat_rates` (Top 12 by `customer_count`) — Y: `first_category_en`, X: `repeat_rate_pct`.
- **Visual 3 (Stacked Bar / Donut):** `mart_customer_churn_risk` — `churn_risk_tier` (`Low`, `Medium`, `High`, `Very High`), Values: `COUNT(customer_unique_id)` & `SUM(monetary_brl)`.
- **Page Footnote:** *"Observational driver associations (logistic regression) do not prove causation; see `docs/phase3_analysis_report.md`."*

### Page 3 — What to Do & What It Is Worth (*Segment LTV & Campaign ROI*)
- **Slicer:** `mart_campaign_scenarios[scenario_id]` and `mart_roi_sensitivity[gross_margin_pp]`.
- **Visual 1 (Clustered Bar Chart):** `mart_segment_ltv` — `rfm_segment` vs. `total_revenue_brl` & `modeled_total_gross_profit_brl`.
- **Visual 2 (Bar Chart with Zero Reference Line):** `mart_campaign_scenarios` — `scenario_name` vs. `net_profit_brl` (conditional green/red) with tooltip showing `roi_pct` and `breakeven_uplift_pp`.
- **Visual 3 (Matrix Heatmap):** `mart_roi_sensitivity` — Rows: `uplift_pp`, Columns: `gross_margin_pp`, Values: `net_profit_brl`.
- **Page Footnote:** *"Modeled Scenarios ≠ Observed Facts: 30% gross margin, discounts, and uplift assumptions require A/B holdout validation."*
