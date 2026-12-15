# Phase 2 Star Schema Reconciliation Report

- **Database:** `C:\Users\Asif Computers\Desktop\New Projects\retention_roi_analytics\data\olist.db`
- **Overall Status:** **PASS** (17/17 checks passed)

## Control-Total & Integrity Checks

| Check | Staging Expected | Star Schema Actual | Delta | Tolerance | Status |
| --- | ---: | ---: | ---: | ---: | --- |
| `all_orders_count` | 99,441 | 99,441 | 0.00 | 0.00 | PASS |
| `delivered_orders_count` | 96,478 | 96,478 | 0.00 | 0.00 | PASS |
| `all_unique_customers` | 96,096 | 96,096 | 0.00 | 0.00 | PASS |
| `delivered_unique_customers` | 93,358 | 93,358 | 0.00 | 0.00 | PASS |
| `delivered_repeat_customers` | 2,801 | 2,801 | 0.00 | 0.00 | PASS |
| `all_items_count` | 112,650 | 112,650 | 0.00 | 0.00 | PASS |
| `delivered_items_count` | 110,197 | 110,197 | 0.00 | 0.00 | PASS |
| `all_item_revenue_fact_items_brl` | 13,591,643.70 | 13,591,643.70 | 0.00 | 0.01 | PASS |
| `all_item_revenue_fact_orders_brl` | 13,591,643.70 | 13,591,643.70 | 0.00 | 0.01 | PASS |
| `delivered_item_revenue_fact_items_brl` | 13,221,498.11 | 13,221,498.11 | 0.00 | 0.01 | PASS |
| `delivered_item_revenue_fact_orders_brl` | 13,221,498.11 | 13,221,498.11 | 0.00 | 0.01 | PASS |
| `all_freight_brl` | 2,251,909.54 | 2,251,909.54 | 0.00 | 0.01 | PASS |
| `delivered_freight_brl` | 2,198,275.64 | 2,198,275.64 | 0.00 | 0.01 | PASS |
| `all_payment_value_brl` | 16,008,872.12 | 16,008,872.12 | 0.00 | 0.01 | PASS |
| `delivered_payment_value_brl` | 15,422,461.77 | 15,422,461.77 | 0.00 | 0.01 | PASS |
| `foreign_key_violations` | 0 | 0 | 0.00 | 0.00 | PASS |
| `null_english_categories` | 0 | 0 | 0.00 | 0.00 | PASS |

## Spot-Check Verification (3 Orders vs. Raw Staging)

| Case | `order_id` | Items (Raw/Fact) | Price BRL (Raw/Fact) | Freight BRL (Raw/Fact) | Payment BRL (Raw/Fact) | Latest Review (Raw/Fact) | Match |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Repeat customer delivered order | `00018f77f2f0320c557190d7a144bdd3` | 1/1 | 239.90/239.90 | 19.93/19.93 | 259.83/259.83 | 4/4 | PASS |
| Multi-item or multi-review delivered order | `0008288aa423d2a3f00fcb17cd7d8719` | 2/2 | 99.80/99.80 | 26.74/26.74 | 126.54/126.54 | 5/5 | PASS |
| Late delivered order | `0005a1a1728c9d785b8e2b08b904576c` | 1/1 | 145.95/145.95 | 11.65/11.65 | 157.60/157.60 | 1/1 | PASS |
