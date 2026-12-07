# Project Memory: `retention_roi_analytics`

## 1. Current State
- **Stage:** Repository initialized (Session 0).
- **Next Action:** Phase 0 — Confirm public relational e-commerce dataset + license (e.g., Olist; optional UCI Online Retail II cross-check) and choose local SQL engine (SQLite vs. DuckDB).

## 2. Open Decisions
- [ ] **Dataset & License (ADR-001):** Verify exact license and availability of Olist Brazilian E-Commerce (and optionally UCI Online Retail II) before writing ETL code.
- [ ] **SQL Engine (ADR-002):** Select SQLite or DuckDB based on Power BI integration on Windows and window-function ergonomics.
- [ ] **Phase 6 AI Memo Assist (ADR-003):** Decide whether to include fact-ID AI memo drafting or write the 2-page decision memo completely by hand.
- [ ] **Optional TriSyn Extension:** Check if any TriSyn Media client permits anonymized campaign data (strictly optional; do not delay core completion).

## 3. Confirmed Decisions Log
*(Record finalized decisions with date and rationale here.)*

| Date | Decision | Rationale |
| --- | --- | --- |
| — | — | — |

## 4. Lessons Carried Forward (from Projects 1 & 5)
1. **Check domain anomalies before trusting top signals:** In Project 1, a stock split faked the top buying signal. Here, watch for duplicate customer IDs vs. unique customer IDs, canceled orders, bundled items, or zero-price test orders before interpreting repeat rates.
2. **Never trust agent prose over source numbers:** In an earlier project, an AI summary named companies from memory instead of the data. Always reconcile metrics directly against the database and spot-check 3 figures manually.
3. **Keep CI independent of local-only data files:** Earlier CI failed because tests relied on files that only existed locally. Commit tiny, hand-computed test fixtures for all SQL and Python unit tests.

## 5. Measured Results Ledger
*(Populate strictly with observed, verified numbers after Phase 7—do not estimate or pre-fill.)*

| Metric | Value | How Verified / Notes |
| --- | --- | --- |
| Total source orders / revenue reconciled | *Pending* | — |
| SQL & Python unit tests passing | *Pending* | — |
| Repeat-purchase rate / 90-day retention | *Pending* | — |
| ≥3 Sized action recommendations in memo | *Pending* | — |
| CI status | *Pending* | — |
