# Walkthrough & Interview Kit: `retention_roi_analytics`

## 1. Two-Minute Interview Explanation
> *"Most e-commerce portfolios just plot churn datasets—I built an end-to-end retention decision system around a real commercial question: where do Olist's `93,358` customers drop off (`97%` never reorder), what correlates with a second purchase, and what would a retention campaign have to achieve to pay for itself?*
>
> *First, I audited all nine raw CSVs (`1.56M` total rows) and caught three traps before writing any metrics: Olist generates a new `customer_id` per order instead of per person, `547` orders have multiple reviews that would fan out revenue, and `30.5%` of apparent repeat purchases occur within 24 hours—likely split multi-seller checkouts rather than true retention. I designed a 6-table SQLite star schema that reconciled to the raw staging totals to the penny (`17/17` checks, `R$ 13.22M` delivered revenue).*
>
> *Then I wrote the SQL cohort retention, RFM segmentation, and funnel queries, fitted a correlational logistic regression (`n = 92,735`, `ROC-AUC = 0.65`), and built a live-formula Excel ROI simulator anchored on the empirical second-order AOV (`R$ 122.89`). The model showed that low-cost CRM triggers for `New High-Value` and high-propensity category buyers break even at just `0.94–1.36 pp` uplift, whereas a `15%` late-delivery apology voucher loses money (`-58%` ROI) by destroying unit margin. That drove a concrete two-pilot, 10%-holdout A/B recommendation in the final decision memo."*

---

## 2. Five-Minute Walkthrough Script
1. **Business Problem (`README.md`):** Open with the `3.00%` repeat-purchase baseline across `93,358` customers and `R$ 13.22M` delivered item revenue.
2. **Audit & Star Schema (`docs/raw_audit_summary.md`, `sql/schema/`, `docs/reconciliation_report.md`):** Show how `dim_customer` anchors on `customer_unique_id`, how `fact_orders` deduplicates multi-review and split-payment rows, and how `src/reconcile.py` proves `0.00` BRL delta across all 17 checks + 3 spot checks.
3. **Analytics & Drivers (`docs/phase3_analysis_report.md`, `reports/figures/cohort_retention_heatmap.png`):** Walk through right-censored 90-day retention (`2.28%` incl. same-day / `1.99%` strict `>0d`), the `<24h` split-checkout catch (`853` customers), RFM segmentation (`New High-Value` = `29.25%` of revenue), and the correlational logistic regression (`bed_bath_table` `OR = 1.72`, `first_order_item_count` `OR = 1.25`).
4. **Campaign ROI Simulator (`reports/campaign_roi_simulator.xlsx`, `docs/phase4_economics_report.md`):** Show how editable margin, discount, and uplift assumptions compute live break-even thresholds (`S1 = 0.94 pp`, `S2 = 1.36 pp`, `S4 = 4.73 pp`).
5. **Decision Memo (`docs/decision_memo.md`):** Conclude with the 3 sized recommendations and 10% holdout A/B test plan.

---

## 3. Honest Failure & Anomaly-Catch Stories (Interview Gold)
1. **The `<24h` Repeat-Purchase Mirage:** Naive frequency counting reported `2,801` repeat customers (`3.00%`). Checking time-to-2nd-order exposed `853` (`30.45%`) reordering within 24 hours (multi-seller split carts), meaning true post-delivery repeat behavior is only `2.09%`.
2. **The `customer_id` vs. `customer_unique_id` Trap:** Grouping by `fact_orders.customer_id` shows `0%` repeat purchases because Olist issues a new `customer_id` for every checkout; catching this in Phase 1 prevented a completely broken model.
3. **Zero-Variance Predictor Bug in CI Tests:** During Phase 3 test development, `statsmodels.Logit` threw a `LinAlgError` (singular Hessian) on a synthetic 120-row fixture because `first_order_item_count` was constant (`1`) across all synthetic rows, making it collinear with the intercept. Adding an explicit zero-variance predictor filter in `src/analyze.py` and realistic multi-item variation in `tests/test_analytics.py` resolved the bug cleanly.

---

## 4. Resume Bullets
- **Built a reconciled SQLite star schema and customer retention analytics pipeline** across `99,441` Olist e-commerce orders (`R$ 13.59M` GMV), catching per-order ID distortion, multi-review fan-out (`547` orders), and `<24h` split-checkout noise (`30.5%` of repeats) with `17/17` automated reconciliation checks passing at `0.00` delta.
- **Engineered SQL cohort retention, RFM segmentation, correlational logistic regression (`n = 92,735`, `ROC-AUC = 0.65`), and a live-formula Excel Campaign ROI Simulator**, sizing two automated CRM triggers (`0.94–1.36 pp` break-even uplift, modeled `+47–60%` ROI under a `30%` margin assumption) and delivering a 2-page executive decision memo backed by self-contained `pytest` CI checks.
