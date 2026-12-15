# Phase 2 Star Schema Walkthrough

This guide summarizes the 6-table SQLite star schema built in `sql/schema/` (`01_dim_date.sql`–`06_fact_items.sql`) and verified against raw staging (`stg_*`) in `docs/reconciliation_report.md`.

---

## 1. Star Schema Tables & Grain

| Table | Role | Grain (1 Row Per) | Verified Row Count | Key Design Notes |
| --- | --- | --- | ---: | --- |
| `dim_date` | Dimension | Calendar day (`YYYY-MM-DD`) | 800 | Dynamically generated from earliest to latest purchase/delivered/estimated date (`2016-09-04` to `2018-11-12`). |
| `dim_customer` | Dimension | Unique person (`customer_unique_id`) | 96,096 | Resolves `99,441` order-level `customer_id` tokens to `96,096` people; tracks `first_delivered_cohort_month` and `is_repeat_delivered`. |
| `dim_product` | Dimension | Product (`product_id`) | 32,951 | Fixes Olist's `lenght` typos, maps `610` NULL categories to `'unknown'`, and translates `pc_gamer` & `small_kitchen_appliances`. |
| `dim_seller` | Dimension | Seller (`seller_id`) | 3,095 | Preserves seller zip prefix, city, and state. |
| `fact_orders` | Fact | Order (`order_id`) | 99,441 | Retains all `99,441` orders for source reconciliation; pre-aggregates items, payments, latest review, delivery delay, and `delivered_order_seq`. |
| `fact_items` | Fact | Order line item (`order_id`, `order_item_id`) | 112,650 | Links items to `fact_orders`, `dim_customer`, `dim_product`, `dim_seller`, and `dim_date` with `price_brl`, `freight_value_brl`, and `gross_item_value_brl`. |

---

## 2. Five Real Olist Data Traps Solved by This Schema

1. **Per-Order `customer_id` vs. Per-Person `customer_unique_id`:**
   - Olist issues a fresh `customer_id` on every order (`99,441` IDs for `96,096` unique people). Grouping by `customer_id` would show `0%` repeat purchases; `dim_customer` and both fact tables anchor strictly on `customer_unique_id`.
2. **252 Customers With Multiple Addresses:**
   - Customers who ordered from more than one city/state/zip are assigned one deterministic address using `ROW_NUMBER()` ordered by latest `order_purchase_timestamp DESC, order_id DESC`.
3. **547 Orders With Multiple Reviews & 103,886 Split Payment Rows:**
   - Joining raw `stg_order_reviews` or `stg_order_payments` directly to orders/items would duplicate revenue. `fact_orders` deduplicates reviews to **1 latest review per order** and pre-aggregates payments to 1 row per order (`payment_value_brl`, `payment_count`, `primary_payment_type`).
4. **8 Delivered Orders Missing Delivery Timestamps:**
   - Retained in `fact_orders` so revenue (`R$ 13,221,498.11`) and repeat rate (`3.00%`) remain 100% reconciled, while setting `delivery_delay_days = NULL` and `is_late_delivery = NULL` so delivery-delay regression excludes only those 8 orders cleanly.
5. **610 NULL & 2 Unmapped Product Categories:**
   - Normalized in `dim_product` (`'unknown'`, `'pc_gamer'`, `'small_kitchen_appliances'`) so `0` products have blank English categories in downstream Power BI slicers or category regressions.

---

## 3. Rebuilding & Verifying
```powershell
python -m src.build_warehouse
python -m src.reconcile
```
All 17 control-total and foreign-key integrity checks and 3 raw-order spot checks pass with `0.00` delta in [docs/reconciliation_report.md](reconciliation_report.md).
