# Privacy Policy (`retention_roi_analytics`)

- **Effective Date:** 2026-12-20
- **Operator & Contact:** Muhammad Kamal (`muhammad.kamal.hq@gmail.com`)

*(Informational template tailored to this offline analytics project; not legal advice.)*

## 1. Data Scope & Offline Execution
This project runs **100% offline**. It has no web server, no user login, no forms, no cookies, no analytics SDKs, and no third-party API calls. Zero data is transmitted externally.

## 2. Dataset & Pseudonymous Identifiers
- The analysis uses the public historical **Brazilian E-Commerce Public Dataset by Olist** (`2016–2018`, licensed `CC BY-NC-SA 4.0`).
- **Raw data is NOT included in this repository:** All 9 raw CSVs (`data/raw/`) and the local SQLite database (`data/olist.db`) plus generated CSV exports (`dashboard/exports/`) are gitignored.
- Olist records contain pseudonymous hash identifiers (`customer_unique_id`), 5-digit zip prefixes, city/state, and historical order/review metadata — no real names, emails, or street addresses.
- **Power BI `.pbix` Notice:** The committed `dashboard/retention_roi_dashboard.pbix` currently embeds the pseudonymous `mart_customer_churn_risk` table (`93,358` hash rows) to power Page 2's donut chart. An aggregated-only rebuild plan removing all `customer_unique_id` rows is documented in `proposals/pbix_aggregated_only_plan.md` (awaiting owner approval).

## 3. Children's Data & Contact
This portfolio analytics repository is not directed at children under 13. Questions regarding data attribution or privacy may be sent to `muhammad.kamal.hq@gmail.com`.
