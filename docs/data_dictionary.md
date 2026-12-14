# Phase 1 Data Dictionary & Framing Template

> **Ownership Note:** Muhammad fills in all KPI definitions, grain decisions, and outlier/cancellation rules in this document during **Phase 1 (Frame & Audit)** after running `python -m src.audit`.

---

## 1. Business Question & Decision Supported
- **Primary Question:** *(Define the exact retention & campaign decision this analysis supports.)*
- **Target Audience / Decision Maker:** *(e.g., Head of Growth / Marketing Lead)*
- **Decision Triggered:** *(What budget, targeting, or operational decision changes based on this memo?)*

---

## 2. Core KPI Definitions

| KPI Name | Exact Formula | Entity / Grain | Included Order Statuses | Notes / Edge Cases |
| --- | --- | --- | --- | --- |
| **Repeat-Purchase Rate** | *TBD* | `customer_unique_id` | *TBD* | *Clarify how same-day / multi-order edge cases are handled.* |
| **90-Day Customer Retention** | *TBD* | `customer_unique_id` | *TBD* | *Define acquisition cohort date & 90-day window.* |
| **Revenue per Customer** | *TBD* | `customer_unique_id` | *TBD* | *Specify item price vs. price + freight vs. payment value.* |
| **Customer Lifetime Value (LTV)** | *TBD* | `customer_unique_id` | *TBD* | *Specify gross revenue vs. gross-margin-adjusted LTV.* |

---

## 3. Source Tables & Key Grain (Olist)

> **Critical Olist Grain Check:** In Olist, `olist_customers_dataset.csv` contains **both** `customer_id` (unique *per order*) and `customer_unique_id` (unique *per person*). Customer-level retention and repeat-purchase metrics MUST group by `customer_unique_id`.

| Staging Table | Source CSV | Expected Grain | Candidate Key(s) | Notes |
| --- | --- | --- | --- | --- |
| `stg_customers` | `olist_customers_dataset.csv` | 1 row per order-level customer token | `customer_id` | Maps `customer_id` → `customer_unique_id` |
| `stg_orders` | `olist_orders_dataset.csv` | 1 row per order | `order_id` | Contains `order_status` & lifecycle timestamps |
| `stg_order_items` | `olist_order_items_dataset.csv` | 1 row per item within an order | `(order_id, order_item_id)` | Contains `price` & `freight_value` |
| `stg_order_payments` | `olist_order_payments_dataset.csv` | 1 row per payment installment/method | `(order_id, payment_sequential)` | Sum to order level carefully to avoid fan-out |
| `stg_order_reviews` | `olist_order_reviews_dataset.csv` | 1 row per review | `review_id` | Check if 1 order can have multiple reviews |
| `stg_products` | `olist_products_dataset.csv` | 1 row per product | `product_id` | Join category translation for English names |
| `stg_sellers` | `olist_sellers_dataset.csv` | 1 row per seller | `seller_id` | — |
| `stg_geolocation` | `olist_geolocation_dataset.csv` | Multiple rows per zip prefix | `geolocation_zip_code_prefix` | Aggregate before joining to prevent row multiplication |
| `stg_category_translation` | `product_category_name_translation.csv` | 1 row per Portuguese category | `product_category_name` | Check for unmapped categories |

---

## 4. Outlier, Cancellation & Missing-Data Treatment Rules
*(Document exact rules after inspecting `docs/raw_audit_summary.md`.)*

1. **Order Statuses Included vs. Excluded:** *TBD (e.g., `delivered` vs. `shipped`, `canceled`, `unavailable`)*
2. **Missing Delivery / Approval Timestamps:** *TBD*
3. **Zero / Negative / Extreme Order Values & Freight:** *TBD*
4. **Duplicate Reviews or Multi-Payment Fan-Out Guard:** *TBD*
5. **Unmapped Product Categories:** *TBD*
