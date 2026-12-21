# Customer Retention and Campaign ROI Analytics

## Business Problem & Decision Supported
Most e-commerce customers purchase once and never return (`97.00%` single-purchase rate across `93,358` delivered Olist customers). Before committing marketing budget to retention campaigns, commercial and marketing leadership need to answer three questions:
1. **Where** in the post-purchase lifecycle do we lose customers?
2. **Why** (which order, delivery, review, or product factors correlate with repeat purchase)?
3. **What is a retention campaign worth**, and what incremental uplift is needed for it to break even?

This project pairs a reconciled 6-table SQLite star schema, hand-structured SQL cohort/RFM/funnel analytics, a correlational logistic regression driver model, and a live-formula Excel campaign ROI simulator with a 3-page Power BI dashboard blueprint and a **2-page executive decision memo**.

---

## Project Status
- **Stage:** **Complete (`v1.0.0`)** — Phases 0–5 & 7 verified locally (`17/17` pytest passing); 3-page Power BI Desktop dashboard (`.pbix`), PDF export, and screenshots included; GitHub Actions CI configured.

---

## Architecture
```text
Raw Olist CSVs (data/raw/olistbr/, gitignored)
  │
  ▼  src/audit.py & src/load_raw.py
SQLite Staging Tables (stg_* in data/olist.db, gitignored)
  │
  ▼  sql/schema/ (01_dim_date.sql .. 06_fact_items.sql) + src/build_warehouse.py
SQLite Star Schema (dim_date, dim_customer, dim_product, dim_seller, fact_orders, fact_items)
  │  └─► src/reconcile.py (17/17 control totals + 3 spot checks = PASS, 0.00 delta)
  │
  ├──► sql/analytics/ + src/analyze.py (cohorts, RFM, funnel, Logit ORs, churn-risk score, heatmap)
  ├──► src/economics.py (Segment LTV, 4 ROI scenarios, sensitivity grid, live Excel simulator)
  └──► src/deliver.py (10 Power BI CSV exports + 3 executive companion PNGs)
         │
         ▼
  2-Page Decision Memo (docs/decision_memo.md) + 3-Page Power BI Blueprint + Walkthrough Kit
```

---

## Verified Results

### 1. Source Reconciliation & Data Quality
- **Control Totals ([docs/reconciliation_report.md](docs/reconciliation_report.md)):** **17 / 17** checks and **3 / 3** raw-order spot checks pass with **`0.00`** BRL delta and **`0`** foreign-key violations across `99,441` all-status orders (`R$ 13,591,643.70` item price) and `96,478` delivered orders (`R$ 13,221,498.11` item price, `93,358` unique `customer_unique_id`s).
- **Traps Caught:** Mapped per-order `customer_id` to `customer_unique_id`, deduplicated `547` multi-review orders to 1 latest review, pre-aggregated `103,886` split-payment rows, and mapped `610` NULL + `2` unmapped product categories (`pc_gamer`, `small_kitchen_appliances`).

### 2. Retention, Funnel & Correlational Drivers ([docs/phase3_analysis_report.md](docs/phase3_analysis_report.md))
- **Repeat-Purchase Baseline:** `3.00%` (`2,801 / 93,358`), of which **`30.45%` (`853` customers)** reorder within `<24h` (likely split multi-seller checkouts), leaving **`2.09%` (`1,948`)** true `>24h` repeat buyers.
- **Right-Censored 90-Day Retention (`<= 2018-05-31`, `n = 75,320`):** **`2.28%`** (`1,714`) including same-day orders; **`1.99%`** (`1,502`) strictly `>0` days. **`68.08%`** of all repeat purchases happen within 90 days.
- **High-Value Target Pool:** `New High-Value` (`14,479` customers, `R$ 3.87M`, `29.25%` of revenue) and `At-Risk High-Value` (`6,934` customers, `R$ 1.73M`, `13.09%`) represent `42.34%` of revenue at `0%` repeat.
- **Correlational Drivers (`Logit`, `n = 92,735`, `ROC-AUC = 0.6525`, `Pseudo-R² = 0.0304`):** `bed_bath_table` (`OR = 1.72`), `furniture_decor` (`OR = 1.60`), `sports_leisure` (`OR = 1.46`), `first_order_item_count` (`OR = 1.25`), and `review_score` (`OR = 1.04`, `p = 0.0088`) associate positively with repeat buying; `log_first_order_revenue` associates negatively (`OR = 0.8854`).

### 3. Campaign Economics & Decision Memo *(Modeled Scenarios ≠ Observed Facts)*
Using empirical 2nd+ order AOV (**`R$ 122.89`**) and an explicit **`30%` assumed gross margin** ([docs/phase4_economics_report.md](docs/phase4_economics_report.md), [reports/campaign_roi_simulator.xlsx](reports/campaign_roi_simulator.xlsx)):
- **S1 (`New High-Value` CRM Trigger, `N = 14,479`, `5%` voucher):** Breaks even at **`0.94 pp`** uplift; models **`+R$ 2,500.62`** net profit (`+59.94%` ROI) at `+1.50 pp`.
- **S2 (Home/Decor/Sports Cross-Sell, `N = 11,898`, `8%` voucher):** Breaks even at **`1.36 pp`** uplift; models **`+R$ 2,053.84`** net profit (`+46.90%` ROI) at `+2.00 pp`.
- **S4 (`15%` Late-Delivery Recovery, `N = 4,038`):** Unprofitable (`-R$ 2,030.31`, `-57.70%` ROI, `4.73 pp` break-even) due to discount margin compression — rejected in [docs/decision_memo.md](docs/decision_memo.md).

---

## Key Deliverables & Visuals
- **Executive Decision Memo:** [docs/decision_memo.md](docs/decision_memo.md)
- **Live-Formula ROI Simulator:** [reports/campaign_roi_simulator.xlsx](reports/campaign_roi_simulator.xlsx)
- **Power BI 3-Page Dashboard:** [dashboard/retention_roi_dashboard.pbix](dashboard/retention_roi_dashboard.pbix) · [dashboard/retention_roi_dashboard.pdf](dashboard/retention_roi_dashboard.pdf) · [Blueprint](dashboard/powerbi_blueprint.md)
- **Power BI Screenshots:** [Page 1 — The Problem](dashboard/screenshots/retention_roi_dashboard_page1.jpg) · [Page 2 — Why Customers Leave](dashboard/screenshots/retention_roi_dashboard_page2.jpg) · [Page 3 — What To Do & ROI](dashboard/screenshots/retention_roi_dashboard_page3.jpg)
- **Walkthrough & Interview Kit:** [docs/walkthrough_and_interview_kit.md](docs/walkthrough_and_interview_kit.md)
- **Figures:** [cohort_retention_heatmap.png](reports/figures/cohort_retention_heatmap.png) · [page1_cohort_retention_and_timing.png](reports/figures/page1_cohort_retention_and_timing.png) · [page2_funnel_and_drivers.png](reports/figures/page2_funnel_and_drivers.png) · [page3_rfm_ltv_and_roi.png](reports/figures/page3_rfm_ltv_and_roi.png)

---

## Reproduce End-to-End
```powershell
# 1. Place the 9 Olist CSV files in data/raw/ (see data/raw/README.md)
python -m src.audit --strict
python -m src.load_raw
python -m src.build_warehouse
python -m src.reconcile
python -m src.analyze
python -m src.economics
python -m src.deliver

# 2. Run self-contained unit & integration test suite (no external download needed)
python -m pytest -v
```

---

## Dataset & Attribution
- **Dataset:** Brazilian E-Commerce Public Dataset by Olist (Kaggle: `olistbr/brazilian-ecommerce`).
- **License:** [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) (Attribution-NonCommercial-ShareAlike 4.0 International) — applies to both the dataset and derived outputs. Raw CSV files, SQLite databases, and `dashboard/exports/` are **not included** in this repository.
- **Compliance & Audit Docs:** [Privacy Policy](docs/compliance/privacy_policy.md) · [Terms of Service](docs/compliance/terms_of_service.md) · [Licenses & Attribution](docs/compliance/licenses_and_attribution.md) · [PBIX Aggregation Proposal](proposals/pbix_aggregated_only_plan.md) · [Security Audit](SECURITY_AUDIT.md)

---

## Honest Limitations
1. **Correlation ≠ Causation:** Logistic regression results are observational associations on historical 2016–2018 orders (`Pseudo-R² = 0.0304`, `ROC-AUC = 0.6525`); actual retention uplift requires the recommended 10% randomized holdout A/B test.
2. **Modeled Economics Assumptions:** Olist does not include product COGS, fulfillment overhead, or ad/CRM tooling costs; the `30%` gross margin, contact costs, discounts, and uplift rates are explicit scenario inputs, not empirical measurements.
3. **Split-Checkout Noise:** `30.45%` of repeat orders occur within `<24h`, likely reflecting multi-seller cart splitting rather than genuine repeat visits; true `>24h` retention (`2.09%`) is lower than headline frequency counts suggest.
4. **Public Historical Scope & Local Power BI Assembly:** Data reflects a 2016–2018 Brazilian marketplace cohort; the assembled `.pbix`, PDF export, and screenshots are committed alongside the blueprint and CSV export script (`dashboard/exports/` remains gitignored to avoid committing raw 93k-row CSVs).
