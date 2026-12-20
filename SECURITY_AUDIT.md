# Security & Compliance Audit Report (`retention_roi_analytics`)

- **Audit Date:** 2026-12-20
- **Repository:** `retention_roi_analytics` (branch: `security-compliance-audit`, base `main`: `f1f7bf9`)
- **Contact:** Muhammad Kamal (`muhammad.kamal.hq@gmail.com`)
- **Overall Risk Rating:** **LOW**

## 1. Executive Summary — Top 5 Actions You Must Do Now
1. **Review & merge `security-compliance-audit` → `main`:** Removes unused `scikit-learn`, adds SQL table allowlists, `.env.example`, `gitleaks` pre-commit hook, SHA-pinned CI actions, `CC BY-NC-SA 4.0` compliance docs, and `proposals/pbix_aggregated_only_plan.md`.
2. **Decide on `.pbix` aggregated-only rebuild (`NEEDS APPROVAL`):** Review [proposals/pbix_aggregated_only_plan.md](proposals/pbix_aggregated_only_plan.md) to remove `93,358` pseudonymous `customer_unique_id` rows powering Page 2's `donutChart`. `.pbix` was intentionally left untouched.
3. **Install pre-commit hook locally:** Run `pre-commit install` so `gitleaks` scans future commits.
4. **Enable GitHub Dependabot & Secret Scanning** in repository Settings → Security.
5. **Respect `CC BY-NC-SA 4.0` non-commercial scope** on all derived analyses, screenshots, and shares.

## 2. Feature Map & Audit Phases
| Phase | Status | Reason / Evidence |
| --- | --- | --- |
| Phase 0 — Recon | **Ran** | 100% offline Python CLI + local gitignored SQLite (`data/olist.db`) + committed Power BI `.pbix`. Zero login, zero web server, zero external APIs, zero cookies/payments. |
| Phase 1 — Secrets & Env Vars | **Ran** | Full git history scan: `0` forbidden files, `0` secret hits, `0` emails in repo history. Added `.env.example` (zero required env vars) + `.pre-commit-config.yaml` (`gitleaks`). |
| Phase 2 — Auth & Sessions | **Skipped** | User login/OAuth/sessions not present. |
| Phase 3 — Database (SQLite) | **Ran (molded)** | Own local gitignored SQLite DB. Added `ALLOWED_SQL_TABLES` + `validate_sql_identifier` allowlist on all dynamic SQL table interpolations (`src/build_warehouse.py`, `src/analyze.py`, `src/deliver.py`). |
| Phase 4 — AppSec & Dependencies | **Ran** | Removed unused `scikit-learn>=1.4.0` from `requirements.txt` (`0` imports). Pinned GitHub Actions to full 40-char SHAs (`permissions: contents: read`). `pip-audit` not installed offline. |
| Phase 5 — Compliance Docs | **Ran (Offline-molded)** | Added `docs/compliance/privacy_policy.md`, `terms_of_service.md`, `licenses_and_attribution.md` explicitly documenting **`CC BY-NC-SA 4.0`**, non-commercial scope, ShareAlike terms, attribution, and confirming raw data is excluded. |
| Phase 6 — Verify | **Ran** | `pytest -v`: **18/18 passed**, plus fresh-clone verification. |

## 3. Findings Table
| ID | Severity | Location | Issue | Status | How to Verify |
| --- | --- | --- | --- | --- | --- |
| `RRA-SEC-01` | Low | `requirements.txt` | Unused `scikit-learn>=1.4.0` expanded attack/install surface with zero imports. | **Fixed** | Removed from `requirements.txt`; all tests pass. |
| `RRA-SEC-02` | Low | `src/build_warehouse.py`, `src/analyze.py`, `src/deliver.py` | Dynamic table names interpolated into SQL without explicit allowlist helper. | **Fixed** | `test_validate_sql_identifier_allowlist` in `tests/test_warehouse.py` |
| `RRA-SEC-03` | Low | `.github/workflows/ci.yml` | Actions pinned to mutable tags (`@v4`, `@v5`) instead of commit SHAs. | **Fixed** | Inspect `.github/workflows/ci.yml` |
| `RRA-CMP-01` | Medium | `dashboard/retention_roi_dashboard.pbix` | Embeds `93,358` pseudonymous `customer_unique_id` rows inside `mart_customer_churn_risk` for Page 2 `donutChart`. | **Needs approval** | Untouched; see `proposals/pbix_aggregated_only_plan.md` for aggregated-only rebuild plan. |
| `RRA-CMP-02` | Info | `docs/compliance/licenses_and_attribution.md` | Explicit `CC BY-NC-SA 4.0` license notice for dataset & derived data + non-commercial scope + raw data exclusion. | **Fixed** | Review `docs/compliance/licenses_and_attribution.md` & `README.md` |

## 4. Commits Made (`security-compliance-audit`)
1. `chore(security): remove unused scikit-learn, add .env.example, gitleaks config, and SHA-pinned Actions`
2. `fix(security): allowlist all dynamic SQL table identifiers across warehouse, analytics, and delivery loaders`
3. `docs(compliance): add CC BY-NC-SA 4.0 compliance docs, PBIX aggregation proposal, and SECURITY_AUDIT.md`

## 5. Manual Actions for Owner
1. **Local workstation:** Run `pre-commit install` to enable `gitleaks`.
2. **GitHub → Repo Settings → Security:** Confirm Dependabot alerts and Secret Scanning are enabled on `kamal-hq/retention_roi_analytics`.
3. **Optional `.pbix` shrink:** Approve & execute `proposals/pbix_aggregated_only_plan.md` in Power BI Desktop when ready.

## 6. Shared-Database Notes
Not applicable — `data/olist.db` is local and owned solely by `retention_roi_analytics`.

## 7. Items Deliberately Not Changed
- **`dashboard/retention_roi_dashboard.pbix`:** Left completely untouched (`NEEDS APPROVAL` via `proposals/pbix_aggregated_only_plan.md`).

## 8. Remaining Risks & 30-Day Follow-Up
- Add a scheduled `pip-audit` job to CI once online to monitor CVEs in `pandas`, `statsmodels`, `matplotlib`, and `openpyxl`.
- If you decide to remove pseudonymous IDs from the committed `.pbix`, follow `proposals/pbix_aggregated_only_plan.md`.
