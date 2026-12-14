# Customer Retention and Campaign ROI Analytics

## Business Problem & Decision Supported
Most e-commerce customers purchase once and never return. Before committing marketing budget to retention campaigns, commercial and marketing leadership need to answer three questions:
1. **Where** in the post-purchase lifecycle do we lose customers?
2. **Why** (which order, delivery, review, or product factors correlate with repeat purchase)?
3. **What is a retention campaign worth**, and what uplift or response rate is needed for it to break even?

This project pairs a hand-written SQLite star schema, cohort/RFM analytics, correlational driver modeling, and a scenario-based campaign ROI simulator with a 3-page Power BI dashboard and a **2-page decision memo**.

---

## Project Status
- **Current Stage:** Phase 0 Complete (ADRs locked; repo scaffolded; audit and SQLite staging plumbing verified).
- **Next Up:** Phase 1 — Frame & Audit (download Olist CSVs into `data/raw/`, inspect audit report, finalize `docs/data_dictionary.md`).

---

## Planned Architecture
```text
Raw Olist CSVs (data/raw/, gitignored)
  │
  ▼  src/audit.py & src/load_raw.py (plumbing)
SQLite Staging Tables (stg_*)
  │
  ▼  sql/schema/ (hand-written DDL)
SQLite Star Schema (fact_orders, fact_items, dim_customer, dim_product, dim_date, dim_seller)
  │
  ├──► sql/analytics/ (hand-written SQL: cohorts, RFM, 2nd-purchase funnel, KPIs)
  └──► src/ (logistic regression drivers, churn-risk score, LTV & campaign ROI simulator)
         │
         ▼
  3-Page Power BI Dashboard + 2-Page Decision Memo
```

---

## Quickstart
```powershell
# 1. Place the 9 Olist CSV files in data/raw/ (see data/raw/README.md)

# 2. Inspect raw files, null counts, duplicates, and order status distribution
python -m src.audit

# 3. Load raw CSVs into SQLite staging tables (data/olist.db)
python -m src.load_raw

# 4. Run automated tests (uses tiny self-contained fixtures)
pytest -v
```

---

## Dataset & Attribution
- **Dataset:** Brazilian E-Commerce Public Dataset by Olist (Kaggle: `olistbr/brazilian-ecommerce`).
- **License:** [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) (Attribution-NonCommercial-ShareAlike 4.0 International).
- Raw CSV files are **not** redistributed in this repository; see [data/raw/README.md](data/raw/README.md) for download instructions.

---

## Results
*Pending — results will be recorded here only after reconciliation, hand-computed fixture tests, and Phase 5/7 completion.*

## Honest Limitations
*Pending — will be completed alongside the final analysis, covering correlational vs. causal interpretation, public dataset scope, and modeled campaign scenario assumptions.*
