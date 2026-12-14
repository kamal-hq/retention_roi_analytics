# Raw Dataset Audit Summary

- **Raw Directory:** `C:\Users\Asif Computers\Desktop\New Projects\retention_roi_analytics\data\raw`
- **Files Found:** 9 / 9

## Table Overview

| Staging Table | Filename | Status | Rows | Columns | Duplicate Key Rows | Total Null Cells |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| `stg_customers` | `olist_customers_dataset.csv` | Found | 99,441 | 5 | 0 | 0 |
| `stg_orders` | `olist_orders_dataset.csv` | Found | 99,441 | 8 | 0 | 4,908 |
| `stg_order_items` | `olist_order_items_dataset.csv` | Found | 112,650 | 7 | 0 | 0 |
| `stg_order_payments` | `olist_order_payments_dataset.csv` | Found | 103,886 | 5 | 0 | 0 |
| `stg_order_reviews` | `olist_order_reviews_dataset.csv` | Found | 99,224 | 7 | 814 | 145,903 |
| `stg_products` | `olist_products_dataset.csv` | Found | 32,951 | 9 | 0 | 2,448 |
| `stg_sellers` | `olist_sellers_dataset.csv` | Found | 3,095 | 4 | 0 | 0 |
| `stg_geolocation` | `olist_geolocation_dataset.csv` | Found | 1,000,163 | 5 | 280009 | 0 |
| `stg_category_translation` | `product_category_name_translation.csv` | Found | 71 | 2 | 0 | 0 |

## Orders Summary (`stg_orders`)

- **Purchase Timestamp Range:** `2016-09-04 21:15:19` to `2018-10-17 17:30:18`

| `order_status` | Count |
| --- | ---: |
| `delivered` | 96,478 |
| `shipped` | 1,107 |
| `canceled` | 625 |
| `unavailable` | 609 |
| `invoiced` | 314 |
| `processing` | 301 |
| `created` | 5 |
| `approved` | 2 |

## Columns With Null Values

- **`stg_orders`:** `order_approved_at` (160), `order_delivered_carrier_date` (1,783), `order_delivered_customer_date` (2,965)
- **`stg_order_reviews`:** `review_comment_title` (87,656), `review_comment_message` (58,247)
- **`stg_products`:** `product_category_name` (610), `product_name_lenght` (610), `product_description_lenght` (610), `product_photos_qty` (610), `product_weight_g` (2), `product_length_cm` (2), `product_height_cm` (2), `product_width_cm` (2)
