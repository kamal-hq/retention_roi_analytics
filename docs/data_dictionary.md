# Phase 1 Data Dictionary, KPI Definitions & Audit Rules

> **Status:** Finalized in Phase 1 (2026-12-14) against `docs/raw_audit_summary.md` and `data/olist.db`.

---

## 1. Business Question & Decision Supported
- **Primary Question:** Most Olist customers buy once and never return (`97.00%` single-purchase rate among delivered customers). Where in the post-purchase lifecycle do we lose them, which order/delivery/review/category factors correlate with repeat purchase, and what uplift and cost parameters would make a targeted retention campaign pay for itself?
- **Target Audience / Decision Maker:** Head of Growth / Marketing Lead & Commercial FP&A Partner.
- **Decision Triggered:** Which customer segments or post-purchase failure modes to target, what operational or CRM lever to prioritize, and the break-even uplift/budget threshold required before launching a retention campaign.

---

## 2. Core KPI Definitions

| KPI Name | Exact Formula | Entity / Grain | Included Order Statuses | Notes / Edge Cases |
| --- | --- | --- | --- | --- |
| **Repeat-Purchase Rate** | `COUNT(DISTINCT customer_unique_id with >= 2 delivered orders) / COUNT(DISTINCT customer_unique_id with >= 1 delivered order)` | `customer_unique_id` | `delivered` only | Baseline = `2,801 / 93,358 = 3.00%`. Always group by `customer_unique_id`, never per-order `customer_id`. |
| **90-Day Customer Retention** | Among customers whose first delivered `order_purchase_timestamp` is at least 90 days before dataset max date (`2018-10-17`) to prevent right-censoring, `%` placing a 2nd delivered order within `1..90` days of their 1st delivered order. | `customer_unique_id` | `delivered` only | Orders placed on the exact same timestamp/day must be inspected carefully when calculating days-to-second-order. |
| **Revenue per Customer** | `SUM(item price on delivered orders) / COUNT(DISTINCT customer_unique_id with >= 1 delivered order)` | `customer_unique_id` | `delivered` only | Primary revenue = ex-freight item `price` (`R$ 13,221,498.11` delivered total). Freight (`R$ 2,198,275.64`) and `payment_value` (`R$ 15,422,461.77`) are stored separately for reconciliation. |
| **Customer Lifetime Value (LTV)** | `(Segment Historical Item Revenue / Segment Unique Customers) * Assumed Gross Margin %` | `customer_unique_id` (by RFM / value segment) | `delivered` only | Historical realized item revenue is measured; gross margin % is an explicit **modeled scenario assumption** in Phase 4 (never presented as observed margin). |

---

## 3. Source Tables & Verified Row Counts

> **Critical Olist Grain Check:** `olist_customers_dataset.csv` has `99,441` unique `customer_id` tokens (1 per order) mapping to `96,096` unique `customer_unique_id` people (`93,358` among `delivered` orders). All customer retention metrics MUST group by `customer_unique_id`.

| Staging Table | Source CSV | Verified Rows | Expected Grain | Candidate Key(s) | Audit Findings |
| --- | --- | ---: | --- | --- | --- |
| `stg_customers` | `olist_customers_dataset.csv` | 99,441 | 1 row per order-level customer token | `customer_id` | 0 nulls, 0 duplicate keys; `96,096` unique `customer_unique_id` |
| `stg_orders` | `olist_orders_dataset.csv` | 99,441 | 1 row per order | `order_id` | `96,478` `delivered`; range `2016-09-04` to `2018-10-17` |
| `stg_order_items` | `olist_order_items_dataset.csv` | 112,650 | 1 row per item within an order | `(order_id, order_item_id)` | `775` non-delivered orders lack items; `0` delivered orders lack items |
| `stg_order_payments` | `olist_order_payments_dataset.csv` | 103,886 | 1 row per payment installment/method | `(order_id, payment_sequential)` | `1` order lacks payment row (`1` delivered); `9` rows `<= 0`; `3` `not_defined` |
| `stg_order_reviews` | `olist_order_reviews_dataset.csv` | 99,224 | 1 row per review | `review_id` | `814` duplicate `review_id`s; `547` orders have `> 1` review |
| `stg_products` | `olist_products_dataset.csv` | 32,951 | 1 row per product | `product_id` | `610` products have NULL category/name/photo metadata; `2` missing dimensions |
| `stg_sellers` | `olist_sellers_dataset.csv` | 3,095 | 1 row per seller | `seller_id` | 0 nulls, 0 duplicate keys |
| `stg_geolocation` | `olist_geolocation_dataset.csv` | 1,000,163 | Multiple rows per zip prefix | `(zip_prefix, lat, lng)` | `280,009` duplicate coord rows; aggregate before joining if used |
| `stg_category_translation` | `product_category_name_translation.csv` | 71 | 1 row per Portuguese category | `product_category_name` | `2` non-null product categories unmapped |

---

## 4. Confirmed Outlier, Cancellation & Missing-Data Treatment Rules

1. **Order Statuses Included vs. Excluded (Rule 1):**
   - Retain all `99,441` orders in `fact_orders` with `order_status` preserved so star-schema totals reconcile 100% to raw source counts.
   - Filter all retention, cohort, RFM, revenue-per-customer, and LTV KPIs strictly to `order_status = 'delivered'` (`96,478` orders, `0` orders missing items, `93,358` unique customers).
2. **Primary Revenue Definition (Rule 2):**
   - Use item `price` only (ex-freight GMV) for Revenue per Customer and LTV.
   - Store `freight_value` and order-aggregated `payment_value` as separate columns on `fact_orders` for reconciliation and shipping-cost context.
3. **Multi-Review & Duplicate Review Deduplication (Rule 3a):**
   - Deduplicate `stg_order_reviews` to **1 latest review per `order_id`** (ordered by `review_answer_timestamp DESC`, `review_creation_date DESC`, `review_id DESC`) before joining to `fact_orders` so the `547` multi-review orders never cause row fan-out.
4. **Missing Delivery Dates on Delivered Orders (Rule 3b):**
   - Keep the `8` `delivered` orders with `order_delivered_customer_date IS NULL` in `fact_orders` for revenue and retention KPIs; set `delivery_delay_days = NULL` and exclude them only from delivery-delay driver/regression models. (Also note `14` delivered orders missing `order_approved_at`.)
5. **Product Category Normalization (Rule 3c):**
   - Map `610` `NULL` product categories to `'unknown'`.
   - Explicitly translate the `2` unmapped Portuguese categories in `dim_product`:
     - `'pc_gamer'` → `'pc_gamer'`
     - `'portateis_cozinha_e_preparadores_de_alimentos'` → `'small_kitchen_appliances'`
6. **Multi-Payment & Geolocation Fan-Out Guards:**
   - Aggregate `stg_order_payments` to 1 row per `order_id` (`SUM(payment_value)`, primary/concatenated payment type) before joining to `fact_orders`; handle the `1` delivered order without a payment row via `LEFT JOIN` (`COALESCE(payment_value, 0)` or `NULL` flagged).
   - Never join raw `stg_geolocation` directly to `fact_orders` or `dim_customer`; aggregate by `geolocation_zip_code_prefix` first if geographic coordinates are needed.
7. **Item Value Checks:**
   - `0` items have `price <= 0` (`min = R$ 0.85`, `max = R$ 6,735.00`); `0` items have `freight_value < 0` (`383` have `freight_value = 0`, representing valid free-shipping items). Retain all valid item rows.

---

## 5. Phase 1 Source Control Totals (for Phase 2 Reconciliation)

| Scope | Orders | Unique Customers (`customer_unique_id`) | Items | Item Price (BRL) | Freight (BRL) | Payment Value (BRL) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **All Raw Orders** | 99,441 | 96,096 | 112,650 | 13,591,643.70 | 2,251,909.54 | 16,008,872.12 |
| **Delivered Only (KPI Scope)** | 96,478 | 93,358 | 110,197 | 13,221,498.11 | 2,198,275.64 | 15,422,461.77 |
