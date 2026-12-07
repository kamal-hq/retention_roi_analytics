# Design Specification: Customer Retention and Campaign ROI Analytics

## 1. Business Problem & Decision Context
Most e-commerce customers purchase once and never return. Leadership needs to know:
1. **Where** in the post-purchase lifecycle do we lose customers?
2. **Why** (which order, delivery, review, or product factors correlate with repeat purchase)?
3. **What is a retention campaign worth**, and what response/uplift rate is required for it to break even?

**Primary Output:** A **2-page decision memo** backed by a reconciled SQL star schema, statistical analysis, ROI simulator, and a 3-page Power BI dashboard—not just exploratory charts.

## 2. Data Scope & Quality Audit
- **Candidate Dataset:** A public relational e-commerce dataset containing orders, customers, payments, reviews, and deliveries (e.g., Olist Brazilian E-Commerce; verify license and availability in Phase 0).
- **Optional Cross-Check:** Transaction-level retail dataset such as UCI Online Retail II (also license-checked before use).
- **Optional Future Extension:** Anonymized campaign data from a TriSyn Media client (only with explicit permission).
- **Audit Deliverables:**
  - Complete data dictionary defining every source field and derived KPI
  - Quality check report (nulls, duplicate IDs, timestamp ordering, orphan keys)
  - Documented outlier and edge-case treatment (canceled orders, negative/zero values, extreme freight or order amounts)

## 3. Data Model (Hand-Written SQL Star Schema)
- **Fact Tables:**
  - `fact_orders` (grain: order)
  - `fact_items` (grain: order line item)
- **Dimension Tables:**
  - `dim_customer` (note: distinguish unique customer entity vs. per-order customer ID if applicable in dataset)
  - `dim_product`
  - `dim_date`
  - `dim_seller`

## 4. Core KPIs (Defined in Data Dictionary)
- Repeat-purchase rate
- 90-day customer retention rate
- Revenue per customer
- Customer Lifetime Value (LTV) by segment

## 5. Analytical Modules
1. **Cohort Retention Analysis:** Monthly/quarterly acquisition cohorts, retention table, and heatmap.
2. **RFM Segmentation:** Recency, Frequency, Monetary scoring and segment definitions.
3. **Second-Purchase Funnel:** Drop-off from 1st order → delivered → reviewed → 2nd purchase window.
4. **Repeat-Purchase Drivers (Logistic Regression):** Predictors such as delivery delay (actual vs. estimated), review score, first-order value, and product category. Explicitly report odds/coefficients as **correlational**, not causal.
5. **Churn-Risk Score:** Practical scoring output identifying at-risk single-purchase or cooling-off cohorts for targeting.

## 6. Campaign Economics & ROI Simulator
- **LTV by Segment:** Baseline margin-adjusted value per customer segment.
- **Assumptions Sheet:** Explicit editable inputs for target audience size, expected uplift, campaign cost per customer / fixed cost, gross margin %, and discount cost.
- **Outputs:** Projected incremental orders/revenue, net profit, ROI %, **break-even uplift threshold**, and a **sensitivity table** across varying uplift and cost/margin assumptions.

## 7. Deliverables
1. **3-Page Power BI Dashboard:**
   - *Page 1 — The Problem:* Retention baseline, cohort decay, repeat-purchase gap.
   - *Page 2 — Why Customers Leave:* Funnel drop-off, delivery delay / review score / category correlations, RFM & churn-risk segments.
   - *Page 3 — What to Do & What It Is Worth:* Target segments, campaign ROI scenario outputs, break-even thresholds.
2. **2-Page Decision Memo:** Executive question, key findings (≥3 insights each tied to a sized recommended action), scenario economics, and honest limitations.
3. **Short Walkthrough:** Concise guide/recording script explaining the workflow and findings.

## 8. Acceptance Criteria Checklist
- [ ] Revenue and order totals reconcile to the raw source extract.
- [ ] Every KPI is formally defined in the data dictionary.
- [ ] At least 3 distinct insights, each ending in a concrete recommended action with a sized financial value.
- [ ] Limitations clearly stated (correlational drivers, public dataset generalizability, scenario assumptions).
- [ ] 3-page Power BI dashboard finished.
- [ ] 2-page decision memo finished.
- [ ] Unit tests pass for all key SQL metrics on a tiny hand-computed fixture, with CI green.

## 9. Key Risks & Mitigations
| Risk | Mitigation |
| --- | --- |
| Dataset license restrictions | Verify dataset license and redistribution rules in Phase 0 before committing/publishing. |
| Over-claiming causation from regression | Enforce explicit correlational wording in code, dashboard labels, and decision memo. |
| Scenario numbers mistaken for facts | Isolate all campaign math behind an explicit Assumptions table and label outputs as modeled scenarios. |
| Model tinkering delays finishing memo | Time-box Phase 3 (1–2 sessions max) and keep regression simple (logistic regression only). |
