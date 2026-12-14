# Project Memory: `retention_roi_analytics`

## 1. Current State
- **Stage:** Phase 1 complete (Session 2).
- **Next Action:** Phase 2 (Hand-Written SQL Star Schema) — Muhammad authors DDL & ETL SQL in `sql/schema/` for `dim_customer`, `dim_product`, `dim_seller`, `dim_date`, `fact_orders`, and `fact_items`, then reconciles to Phase 1 control totals.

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
| Total source orders / revenue reconciled | *Pending Phase 2 star schema* | Raw control totals captured: `99,441` total (`R$ 13,591,643.70` item price); `96,478` delivered (`R$ 13,221,498.11` item price) |
| SQL & Python unit tests passing | *Pending* | — |
| Repeat-purchase rate / 90-day retention | *Pending* | — |
| ≥3 Sized action recommendations in memo | *Pending* | — |
| CI status | *Pending* | — |
