# Architecture Notes: `retention_roi_analytics`

## 1. High-Level Data & Analytics Flow

```text
+-----------------------------------+
| Raw Public Dataset CSVs           |
| (gitignored if large; license     |
|  verified in Phase 0)             |
+-----------------+-----------------+
                  |
                  v
+-----------------------------------+
| Phase 1: Audit & Cleaning         |
| - Schema/null/outlier checks      |
| - Cancellation & anomaly rules    |
| - Source control-total capture    |
+-----------------+-----------------+
                  |
                  v
+-----------------------------------+
| Phase 2: Hand-Written SQL Schema  |
| (SQLite / DuckDB Star Schema)     |
| - fact_orders, fact_items         |
| - dim_customer, dim_product,      |
|   dim_date, dim_seller            |
+--------+-----------------+--------+
         |                 |
         v                 v
+-----------------+ +-----------------------+
| SQL Analytics   | | Python Modeling &     |
| - Cohorts       | | Economics             |
| - RFM segments  | | - Logistic regression |
| - 2nd-order     | | - Churn-risk score    |
|   funnel        | | - LTV & ROI simulator |
+--------+--------+ +-----------+-----------+
         |                      |
         +----------+-----------+
                    |
                    v
+-----------------------------------+
| Phase 7: Verification & CI        |
| - Source revenue reconciliation   |
| - 3 manual spot checks            |
| - Tiny-fixture SQL unit tests     |
+-----------------+-----------------+
                  |
                  v
+-----------------------------------+
| Phase 5/6: Deliverables           |
| - 3-page Power BI Dashboard       |
| - 2-page Decision Memo            |
|   (optional P5 fact-ID validator) |
+-----------------------------------+
```

## 2. Proposed Repository Layout (Once Build Begins)
```text
retention_roi_analytics/
├── context.md
├── rules.md
├── design.md
├── architecture_notes.md
├── phase_log.md
├── memory.md
├── README.md
├── data/
│   ├── raw/          # Gitignored raw CSVs + download instructions
│   └── fixtures/     # Tiny hand-computed CSV/SQLite fixtures for CI tests
├── sql/
│   ├── schema/       # Hand-written DDL for star schema tables
│   └── analytics/    # Hand-written SQL for cohorts, RFM, funnel, KPIs
├── src/              # ETL plumbing, regression, churn score, ROI simulator
├── tests/            # Pytest unit tests for SQL metrics & ROI math
├── docs/             # Data dictionary, audit log, 2-page decision memo
├── dashboard/        # Power BI (.pbix) & screenshots
└── .github/workflows/
```

## 3. Verification & CI Design
- **Source Reconciliation:** Compare raw dataset gross/net revenue and order counts against `fact_orders` and `fact_items`, accounting explicitly for excluded canceled/invalid records.
- **Tiny Hand-Computed Fixtures:** Create a minimal ~10–20 row synthetic dataset where cohort retention, RFM scores, repeat rate, and LTV are calculated by hand on paper/spreadsheet. CI executes the production SQL against this fixture so CI never depends on downloading multi-megabyte external files.
- **Optional Phase 6 AI Guardrail:** If AI is used to draft prose for the memo, all numerical claims must map to a generated `facts.json` with fact IDs and pass a validator check modeled on Project 5 (`sec_13f_autopilot`).

## 4. Architecture Decision Records (ADR)
| ID | Decision | Status | Chosen Option & Rationale |
| --- | --- | --- | --- |
| ADR-001 | Public relational e-commerce dataset & license | Open | Candidate: Olist Brazilian E-Commerce (verify license first); optional UCI Online Retail II cross-check. |
| ADR-002 | Local SQL engine (SQLite vs. DuckDB) | Open | Evaluate Power BI connector compatibility on Windows + SQL window function support. |
| ADR-003 | Phase 6 AI memo assist | Open | Decide whether to draft memo purely manually or test P5 fact-ID validator on memo draft. |
