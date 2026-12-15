# Project Memory: `retention_roi_analytics`

## 1. Current State
- **Stage:** **Project 3 Complete (`v1.0.0`)** — Phases 0–5 & 7 verified (Session 6).
- **Next Action:** Optional Power BI Desktop `.pbix` assembly using `dashboard/powerbi_blueprint.md` and `dashboard/exports/`, then move to **Project 2 (`fin_report_pipeline`)**.

## 2. Open Decisions
- [x] **Dataset & License (ADR-001):** Confirmed Olist Brazilian E-Commerce (Kaggle, **CC BY-NC-SA 4.0**). Raw CSVs excluded from git; attribution included.
- [x] **SQL Engine (ADR-002):** Confirmed **SQLite** (`sqlite3 3.49.1` locally, stdlib in CI).
- [x] **Phase 6 AI Memo Assist (ADR-003):** **Skipped** — write the 2-page decision memo 100% by hand.
- [ ] **Optional TriSyn Extension:** Check if any TriSyn Media client permits anonymized campaign data (strictly optional; do not delay core completion).

## 3. Confirmed Decisions Log
*(Record finalized decisions with date and rationale here.)*

| Date | Decision | Rationale |
| --- | --- | --- |
| 2026-12-14 | **ADR-001:** Olist Brazilian E-Commerce (CC BY-NC-SA 4.0) | Verified CC BY-NC-SA 4.0 allows non-commercial portfolio analysis with attribution; includes orders, items, payments, reviews, and delivery timestamps needed for star schema and repeat-purchase drivers. |
| 2026-12-14 | **ADR-002:** SQLite (`sqlite3`) | Already built into Python 3.12 (`3.49.1`), supports SQL window functions, requires zero external install, and aligns with Project 1. |
| 2026-12-14 | **ADR-003:** Skip Phase 6 AI memo assist | Keeps Project 3 as a 100% hand-written analytical and decision-memo showcase. |
| 2026-12-14 | **Phase 1 Rule 1 (Order Scope):** `delivered` orders only for KPIs | `96,478` delivered orders (`93,358` unique customers, `3.00%` repeat rate, `0` missing items); retain all `99,441` orders in `fact_orders` for raw reconciliation. |
| 2026-12-14 | **Phase 1 Rule 2 (Revenue):** Item `price` only (ex-freight) | Primary Revenue per Customer / LTV uses item `price` (`R$ 13,221,498.11` delivered); store freight (`R$ 2,198,275.64`) and payment value (`R$ 15,422,461.77`) separately. |
| 2026-12-14 | **Phase 1 Rule 3 (Edge Cases):** Review dedup, missing dates, categories | Deduplicate `547` multi-review orders to 1 latest review per order; exclude `8` delivered orders missing delivery date from delay regression only; map `610` null categories to `'unknown'` and translate `pc_gamer` & `portateis_cozinha_e_preparadores_de_alimentos` (`small_kitchen_appliances`). |

## 4. Lessons Carried Forward (from Projects 1 & 5)
1. **Check domain anomalies before trusting top signals:** In Project 1, a stock split faked the top buying signal. Here, watch for duplicate customer IDs vs. unique customer IDs, canceled orders, bundled items, or zero-price test orders before interpreting repeat rates.
2. **Never trust agent prose over source numbers:** In an earlier project, an AI summary named companies from memory instead of the data. Always reconcile metrics directly against the database and spot-check 3 figures manually.
3. **Keep CI independent of local-only data files:** Earlier CI failed because tests relied on files that only existed locally. Commit tiny, hand-computed test fixtures for all SQL and Python unit tests.

## 5. Measured Results Ledger
*(Populate strictly with observed, verified numbers after Phase 7—do not estimate or pre-fill.)*

| Metric | Value | How Verified / Notes |
| --- | --- | --- |
| Total source orders / revenue reconciled | **PASS (17/17 checks, 0.00 delta)** | `99,441` orders (`R$ 13,591,643.70`); `96,478` delivered (`R$ 13,221,498.11`); 3/3 spot checks & 0 FK violations (`docs/reconciliation_report.md`) |
| SQL & Python unit tests passing | **17 / 17 passing** (as of Phase 5/7) | `pytest -v` (`5` plumbing + `3` warehouse + `3` analytics + `5` economics + `1` delivery tests on self-contained `tmp_path` fixtures) |
| Repeat-purchase rate / 90-day retention | **3.00%** repeat (`2,801 / 93,358`); **2.28%** 90d incl. same-day (`1,714 / 75,320`), **1.99%** 90d strict >0d (`1,502 / 75,320`) | `mart_kpi_summary` (`docs/phase3_analysis_report.md`); `853` (`30.45%`) of repeats occur `<24h`; logistic regression `n=92,735`, `ROC-AUC=0.6525`, `Pseudo-R²=0.0304` |
| Modeled campaign ROI scenarios | **S1 +59.94% ROI** (0.94 pp BE), **S2 +46.90% ROI** (1.36 pp BE) | Explicitly modeled scenarios (`30%` assumed margin, `R$ 122.89` empirical 2nd+ order AOV) in `docs/phase4_economics_report.md` & `reports/campaign_roi_simulator.xlsx` |
| ≥3 Sized action recommendations in memo | **3 sized actions** (`docs/decision_memo.md`) | Action 1 (`S1` +R$ 2,500.62 net), Action 2 (`S2` +R$ 2,053.84 net), Action 3 (reject `S4` -R$ 2,030.31 & fold `S3` onto shared tooling for +R$ 372.99 net) |
| CI status | **Local suite 17/17 PASS; GitHub Actions `.github/workflows/ci.yml` configured** | Ready for remote push & GitHub Actions verification |
