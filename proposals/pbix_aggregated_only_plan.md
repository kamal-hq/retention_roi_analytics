# Proposal: Rebuild `retention_roi_dashboard.pbix` With Aggregated-Only Data (`NEEDS APPROVAL`)

- **Status:** **PROPOSAL ONLY — NOT APPLIED** (existing `dashboard/retention_roi_dashboard.pbix` was intentionally left untouched).
- **Owner Contact:** Muhammad Kamal (`muhammad.kamal.hq@gmail.com`)
- **Date:** 2026-12-20

## 1. Why This Proposal Exists
The committed `dashboard/retention_roi_dashboard.pbix` currently embeds `mart_customer_churn_risk.csv`, which contains `93,358` customer-level rows keyed by pseudonymous `customer_unique_id` hashes (zero names, emails, or street addresses). Replacing that table with a pre-aggregated summary removes all individual customer IDs from the committed Power BI file and shrinks the `.pbix` significantly.

## 2. Exact Visuals & Relationships Depending on `customer_unique_id`
Inspected directly inside `dashboard/retention_roi_dashboard.pbix` (`Report/definition/pages/*/visuals/*/visual.json`):
- **Page 2 (`Why Customers Leave`) → `donutChart`:** Displays customer count and monetary value grouped by `churn_risk_tier` using `mart_customer_churn_risk[customer_unique_id]` and `mart_customer_churn_risk[monetary_brl]`.
- **Model relationship (`dashboard/powerbi_blueprint.md`):** `mart_rfm_segment_summary[rfm_segment]` (`1`) → (`*`) `mart_customer_churn_risk[rfm_segment]`.
- **No other visual in Pages 1 or 3 depends on `customer_unique_id`.**

## 3. Proposed Aggregated Replacement Table (`mart_churn_risk_summary.csv`)
Add a pre-aggregated SQL mart exported by `src/deliver.py`:
```sql
CREATE TABLE mart_churn_risk_summary AS
SELECT
    churn_risk_tier,
    rfm_segment,
    COUNT(*) AS customer_count,
    ROUND(SUM(monetary_brl), 2) AS total_monetary_brl,
    ROUND(AVG(churn_risk_score), 4) AS avg_churn_risk_score
FROM mart_customer_churn_risk
GROUP BY churn_risk_tier, rfm_segment;
```
- Row count drops from **`93,358` customer-level rows** to **`<= 28` aggregated summary rows** (`4` churn tiers × `7` RFM segments).
- Zero `customer_unique_id` values remain in `dashboard/exports/mart_churn_risk_summary.csv` or inside the `.pbix`.

## 4. Rebuild Steps (If Approved)
1. Add `mart_churn_risk_summary` to `src/deliver.py` (keep `mart_customer_churn_risk` local inside gitignored `data/olist.db` for offline scoring).
2. Run `python -m src.deliver` to generate `dashboard/exports/mart_churn_risk_summary.csv`.
3. Open `dashboard/retention_roi_dashboard.pbix` in Power BI Desktop:
   - Import `mart_churn_risk_summary.csv`.
   - Link `mart_rfm_segment_summary[rfm_segment]` (`1`) → (`*`) `mart_churn_risk_summary[rfm_segment]`.
   - Update **Page 2 → `donutChart`** to use `mart_churn_risk_summary[churn_risk_tier]`, `SUM(customer_count)`, and `SUM(total_monetary_brl)`.
   - Remove the `mart_customer_churn_risk` query/table from the Power BI model and refresh.
4. Re-export `dashboard/retention_roi_dashboard.pdf` and `dashboard/screenshots/retention_roi_dashboard_page2.png`.

## 5. Verification & Rollback Plan
- **Verification:** Confirm total customer count across `mart_churn_risk_summary` equals exactly `93,358`, total monetary value equals `R$ 13,221,498.11`, and inspecting the `.pbix` zip confirms zero `customer_unique_id` column references.
- **Rollback:** Revert the commit on the branch (git retains the original `.pbix` snapshot on `main`).
