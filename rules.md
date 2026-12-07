# Working Rules: `retention_roi_analytics`

## 1. Core Portfolio Working Rules
1. **Business problem first:** The README and decision memo open with the business question and the decision they support—never with a dataset tour.
2. **Own the logic (3-question spec):** For every core analytical function or query, specify:
   - What does it receive?
   - What does it return?
   - What are the steps in plain English?
3. **Verify against sources, never against agent prose:** Reconcile revenue and order totals directly to raw source files, spot-check three figures by hand, and add regression tests.
4. **Measure results:** Track and report test counts, reconciliation pass/fail, and scenario sensitivities. Anything not measured must be explicitly stated as unmeasured in the README.
5. **Security habits:** If any API/AI keys are used (e.g., optional Phase 6), keep them in environment variables in a separate terminal the coding agent does not use; free-tier keys with no billing; configure `gitleaks` pre-commit hook; no secrets in logs or repo.
6. **Honest limitations:** Every README includes an explicit, honest Limitations section (correlational findings, public dataset constraints, modeled scenario assumptions).
7. **Definition of Done:**
   - README (problem, architecture, results, limitations)
   - Tests passing with CI green
   - Finished artifact: 3-page Power BI dashboard + 2-page decision memo (+ short walkthrough)
   - Written 2-minute interview explanation + honest failure story
   - Resume bullet with measured/verified numbers
8. **Time-boxing:** One phase per focused 2–3 hour session. If stuck for more than two sessions on an item, cut scope, never quality.

## 2. Ownership Boundary (The Hand-Written Project)
This project explicitly demonstrates that **Muhammad owns the analytical logic**:
- **Muhammad writes directly:**
  - All SQL queries and star schema DDL (`fact_orders`, `fact_items`, `dim_*`)
  - Data dictionary and outlier-treatment rules
  - Cohort retention and RFM segmentation logic
  - Logistic regression setup, churn-risk scoring logic, and statistical interpretation
  - LTV calculation, campaign ROI assumptions, break-even, and sensitivity logic
  - The 2-page decision memo and business recommendations
- **AI / Coding Agent handles only:**
  - Project/folder scaffolding and boilerplate ETL plumbing
  - Automated test harnesses (`pytest` fixtures, CI workflow setup)
  - Code and SQL review (edge cases, readability, performance)
  - Optional Phase 6: drafting memo prose strictly from validated fact-IDs (if enabled), which Muhammad still edits and owns

## 3. Analytical & Statistical Integrity Rules
- **Correlation ≠ Causation:** Observational drivers (delivery delay, review score, first-order value, product category) MUST be framed strictly as associations/correlations, never causal claims.
- **Scenarios ≠ Facts:** Campaign ROI, uplift, audience size, and break-even numbers are modeled scenarios with explicit assumptions—never presented as observed empirical results.
- **Source Reconciliation:** Total orders, customers, and revenue in the modeled database must reconcile cleanly to the raw source extract (accounting for documented exclusions/cancellations).
- **CI Independence:** Unit tests for SQL metrics and Python calculations must run against tiny, hand-computed test fixtures committed to the repo—never against large local-only raw files (lesson learned from Project 1/5 CI failures).
