# Decision Memo: Customer Retention Diagnosis & Retention Campaign ROI

> **Ownership & Review Note (ADR-003):** Grounded strictly in verified Phase 2–4 SQLite marts (`docs/reconciliation_report.md`, `docs/phase3_analysis_report.md`, `docs/phase4_economics_report.md`). Muhammad reviews, edits, and signs off on all final conclusions before sharing.

**TO:** Head of Growth & Commercial FP&A  
**FROM:** Muhammad Kamal, BI & Marketing Analytics  
**DATE:** December 15, 2026  
**SUBJECT:** Where Olist Loses Single-Purchase Customers, What Correlates With Repeat Buying, and Which Retention Campaigns Pay for Themselves  

---

## Executive Summary & Bottom-Line Recommendation
Across `96,478` delivered Olist orders (`R$ 13,221,498.11` ex-freight item revenue), **`97.00%` of the `93,358` unique customers never place a second delivered order**. Worse, `30.45%` (`853` of `2,801`) of apparent repeat buyers reorder within `<24 hours`—likely split multi-seller checkouts rather than true habit retention—leaving an effective `>24h` repeat rate of just **`2.09%` (`1,948` customers)**.

**Decision:** Do **not** launch blanket discounts or reactive `15%` apology vouchers (`S4`, modeled `-57.7%` ROI). Instead, approve a **R$ 8,551.45** automated CRM pilot across two high-leverage segments (`S1` + `S2`) behind a **10% randomized holdout A/B test**, which breaks even at **0.94–1.36 percentage points (pp)** of incremental uplift under conservative empirical 2nd-order AOV (`R$ 122.89`) and a `30%` assumed gross margin.

---

## 1. Where We Lose Customers (Verified Baseline)
- **90-Day Right-Censored Retention:** Among `75,320` customers whose first delivered order occurred at least 90 days before the `2018-08-29` delivered cutoff (`<= 2018-05-31`), only **`2.28%` (`1,714`)** reordered within 90 days including same-day orders, and **`1.99%` (`1,502`)** strictly after day 0.
- **The 90-Day Golden Window:** Among all `2,801` repeat customers, **`50.41%`** reorder within 30 days and **`68.08%`** within 90 days (`30.45%` `<24h`, `19.96%` days 1–30, `17.67%` days 31–90). After day 90, organic reorder probability drops sharply.
- **Revenue Concentration in Unretained Cohorts:** Together, **New High-Value** (`14,479` customers, `R$ 3.87M`, `29.25%` of revenue, `91.2` days avg recency) and **At-Risk High-Value** (`6,934` customers, `R$ 1.73M`, `13.09%`, `219.6` days avg recency) represent **`42.34%` of total revenue (`R$ 5.60M`)** with a **`0.00%`** repeat rate.

---

## 2. Why Customers Leave & What Correlates With Repeat Buying
> **Correlation ≠ Causation:** Logistic regression (`n = 92,735` complete cases, `2,780` repeats, `ROC-AUC = 0.6525`, `McFadden Pseudo-R² = 0.0304`, controlling for observation exposure time) measures observational associations—not causal treatment effects.

1. **Multi-Item Baskets & Category Repeat Affinity:** Customers buying multiple items in order 1 (`OR = 1.25`, `p < 0.0001`) or purchasing in replenishable/home categories—`bed_bath_table` (`OR = 1.72`, `4.42%` repeat), `furniture_decor` (`OR = 1.60`, `4.61%`), and `sports_leisure` (`OR = 1.46`, `3.79%`)—have markedly higher repeat odds than high-ticket single-item orders (`log_first_order_revenue` `OR = 0.8854`, `p < 0.0001`, e.g., `watches_gifts` `2.11%`).
2. **Delivery Delays Operate Through Satisfaction:** Raw repeat rate drops from `3.04%` (`85,745` on-time) to `2.53%` (`7,605` late deliveries). Once `review_score` (`OR = 1.04`, `p = 0.0088`) and `exposure_months` (`OR = 1.09`, `p < 0.0001`) are controlled, `is_late_delivery` attenuates (`OR = 0.9929`, `p = 0.9305`), indicating that delivery failures erode retention primarily via damaged customer satisfaction.

---

## 3. Recommended Actions & Sized Financial Impact
> **Modeled Scenarios ≠ Observed Facts:** Audience counts and repeat AOV (`R$ 122.89` vs. `R$ 137.51` 1st-order AOV) are measured from Olist; gross margin (`30%` baseline, COGS unobserved), discounts, contact costs, and uplift are modeled assumptions in [reports/campaign_roi_simulator.xlsx](../reports/campaign_roi_simulator.xlsx).

| # | Recommended Action | Target Audience (`N`) | Direct Spend | Modeled Impact (at Base Uplift) | Break-Even Uplift |
| --- | --- | --- | ---: | --- | ---: |
| **1** | **Launch Automated Post-Delivery CRM Trigger (`S1`)** | `New High-Value` (`14,479`) | `R$ 4,171.85` (`5%` voucher, `R$ 0.15/cust`) | **`+217` orders**, **`+R$ 2,500.62` net profit (`+59.9%` ROI)** at `+1.50 pp` uplift | **`0.94 pp`** (`136` orders) |
| **2** | **Launch Home/Decor/Sports Cross-Sell (`S2`)** | Recent `F=1` in top 3 categories (`11,898`) | `R$ 4,379.60` (`8%` voucher, `R$ 0.20/cust`) | **`+238` orders**, **`+R$ 2,053.84` net profit (`+46.9%` ROI)** at `+2.00 pp` uplift | **`1.36 pp`** (`162` orders) |
| **3** | **Reject Standalone `15%` Late-Delivery Vouchers (`S4`) & Fold Cooling Repeats (`S3`) Onto Shared Tooling** | Reject `S4` (`4,038`); share tooling for `S3` (`1,600`) | Avoid `R$ 3,519.00` `S4` spend; `R$ 1,200.00` variable `S3` | **Avoid `-R$ 2,030.31` `S4` loss**; removing `R$ 1,500` fixed overhead turns `S3` from `-R$ 1,127.01` to **`+R$ 372.99` (`+31.1%` ROI)** at `+4.00 pp` | `S4`: **`4.73 pp`** (reject); `S3` shared: **`3.05 pp`** |

---

## 4. Rollout Governance & Honest Limitations
- **Validation Gate Before Scaling:** Run Actions 1 and 2 for 60 days with a **10% randomized holdout control group** (`~1,448` and `~1,190` control users) to measure true incremental lift above the `~2%` organic baseline and verify voucher cannibalization before full rollout.
- **Key Limitations:** (1) Historical 2016–2018 Brazilian marketplace patterns may differ from current e-commerce baselines; (2) Olist lacks product COGS, so profitability scales linearly with the `30%` assumed gross margin (`S1` breaks even at `1.25 pp` if margin is `25%`, or `1.67 pp` if margin is `20%`); (3) `<24h` split-seller checkouts inflate naive repeat-purchase counts unless explicitly separated.
