# Phase & Session Log: `retention_roi_analytics`

Each build phase is time-boxed to **one focused 2–3 hour session**. If blocked for more than two sessions, cut scope—never quality.

## Phase Tracker
| Phase | Name | Target Sessions | Status | Key Exit Criteria |
| --- | --- | --- | --- | --- |
| 0 | Pre-flight & License Verification | 0.5–1 | Done | Dataset & license verified; SQL engine chosen; `data/raw` download plan ready. |
| 1 | Frame & Audit | 1 | Done | Business question framed; KPIs defined; data dictionary, quality checks, and outlier rules documented. |
| 2 | Model (Hand-Written SQL) | 1–2 | Done | Star schema (`fact_orders`, `fact_items`, `dim_*`) built; source totals reconciled. |
| 3 | Analyze | 2 | Done | Cohort retention table/heatmap, RFM, 2nd-purchase funnel, logistic regression (correlational), and churn-risk score complete. |
| 4 | Economics | 1 | Done | Segment LTV + campaign ROI simulator with assumptions sheet, break-even, and sensitivity table complete. |
| 5 | Deliver | 2 | Done | 3-page Power BI dashboard blueprint + exports + 3 executive charts + 2-page decision memo + walkthrough finished. |
| 6 | Optional AI Assist | 0–1 | Skipped (per ADR-003) | (If enabled) AI drafts memo from validated fact-IDs; Muhammad edits and owns final prose. |
| 7 | Verify & Closeout | 1 | Done | `17/17` tiny-fixture unit tests passing; 3 manual spot checks verified; README, interview kit & resume bullets done. |

## Session Log
| Session # | Date | Phase | What Was Done | Verification / Next Step |
| --- | --- | --- | --- | --- |
| 0 | 2026-12-07 | Init | Created standalone repository with `context.md`, `rules.md`, `design.md`, `architecture_notes.md`, `phase_log.md`, and `memory.md`. | Initial git commit on `main`. Next: Phase 0 dataset license verification & engine choice. |
| 1 | 2026-12-14 | 0 | Locked ADR-001 (Olist, CC BY-NC-SA 4.0), ADR-002 (SQLite), ADR-003 (Skip Phase 6); scaffolded `.gitignore`, `requirements.txt`, `README.md`, `data/` docs, `docs/data_dictionary.md`, `src/` audit/load plumbing, `tests/test_plumbing.py`, and CI workflow. | Plumbing `pytest` & `python -m src.audit` verified. Next: download Olist CSVs to `data/raw/` and begin Phase 1 (Frame & Audit). |
| 2 | 2026-12-14 | 1 | Ran deep Olist audit across all 9 CSVs (`docs/raw_audit_summary.md`), loaded all 9 `stg_*` tables into `data/olist.db`, locked KPI & outlier/cancellation rules in `docs/data_dictionary.md`, updated `.gitignore` and subfolder CSV resolution. | `5/5` pytest passing; control totals captured (`96,478` delivered orders, `93,358` unique customers, `3.00%` repeat rate, `R$ 13,221,498.11` delivered item revenue). Next: Phase 2 hand-written SQL star schema. |
| 3 | 2026-12-15 | 2 | Built 6-table SQLite star schema (`sql/schema/01_dim_date.sql`..`06_fact_items.sql`), `src/build_warehouse.py`, `src/reconcile.py`, `tests/test_warehouse.py`, and `docs/star_schema_walkthrough.md`. | `17/17` reconciliation checks & `3/3` spot checks PASS (`0.00` delta, `0` FK violations); `8/8` pytest passing. Next: Phase 3 (Analyze). |
| 4 | 2026-12-15 | 3 | Built 4 SQL analytics scripts (`sql/analytics/01_cohort_retention.sql`..`04_first_order_features.sql`), `src/analyze.py`, `tests/test_analytics.py`, `reports/figures/cohort_retention_heatmap.png`, and `docs/phase3_analysis_report.md`. | `11/11` pytest passing; RFM reconciles to `93,358` customers / `R$ 13,221,498.11`; logit `n=92,735` (`ROC-AUC=0.6525`). Next: Phase 4 (Economics & ROI Simulator). |
| 5 | 2026-12-15 | 4 | Built `src/economics.py`, `tests/test_economics.py`, live-formula Excel workbook `reports/campaign_roi_simulator.xlsx`, `mart_segment_ltv`, `mart_campaign_scenarios`, `mart_roi_sensitivity`, and `docs/phase4_economics_report.md`. | `16/16` pytest passing; S1 (`+59.94%` ROI, `0.938` pp BE) & S2 (`+46.90%` ROI, `1.362` pp BE) profitable under `30%` margin assumption. Next: Phase 5 (Deliver). |
| 6 | 2026-12-15 | 5 & 7 | Built `src/deliver.py`, `tests/test_deliver.py`, `dashboard/powerbi_blueprint.md`, 10 Power BI CSV exports (`dashboard/exports/`), 3 executive PNG charts (`reports/figures/page1..3`), `docs/decision_memo.md`, `docs/walkthrough_and_interview_kit.md`, and finalized `README.md`. | `17/17` pytest passing; `17/17` reconciliation PASS (`0.00` delta). Project 3 complete (`v1.0.0`); next: Project 2 (`fin_report_pipeline`). |
