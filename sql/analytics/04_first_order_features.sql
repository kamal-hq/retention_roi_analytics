-- Receives: fact_orders, dim_customer, fact_items, dim_product
-- Returns (Grain): mart_first_order_features — 1 row per delivered customer_unique_id for driver modeling & churn scoring
-- Steps (Plain English):
--   1. Extract each customer's 1st delivered order (delivery delay, review score, revenue, freight, payment).
--   2. Identify primary 1st-order product category (highest item price_brl, tie-broken by order_item_id ASC).
--   3. Join 2nd delivered order timestamp and dataset max timestamp to compute exposure_days and 90-day flags.

DROP TABLE IF EXISTS mart_first_order_features;
CREATE TABLE mart_first_order_features AS
WITH max_deliv AS (
    SELECT MAX(order_purchase_timestamp) AS max_delivered_ts
    FROM fact_orders
    WHERE order_status = 'delivered'
),
second_ord AS (
    SELECT
        customer_unique_id,
        order_purchase_timestamp AS second_purchase_ts
    FROM fact_orders
    WHERE order_status = 'delivered' AND delivered_order_seq = 2
),
first_item_ranked AS (
    SELECT
        fi.order_id,
        dp.product_category_en,
        ROW_NUMBER() OVER (
            PARTITION BY fi.order_id
            ORDER BY fi.price_brl DESC, fi.order_item_id ASC
        ) AS rn
    FROM fact_items fi
    JOIN dim_product dp ON fi.product_id = dp.product_id
),
first_category AS (
    SELECT order_id, product_category_en AS first_category_en
    FROM first_item_ranked
    WHERE rn = 1
)
SELECT
    fo.customer_unique_id,
    fo.order_id AS first_order_id,
    fo.purchase_date AS first_purchase_date,
    dc.first_delivered_cohort_month AS first_cohort_month,
    ROUND(julianday((SELECT max_delivered_ts FROM max_deliv)) - julianday(fo.order_purchase_timestamp), 2) AS exposure_days,
    CASE
        WHEN (julianday((SELECT max_delivered_ts FROM max_deliv)) - julianday(fo.order_purchase_timestamp)) >= 90.0
        THEN 1 ELSE 0
    END AS eligible_90d,
    dc.is_repeat_delivered,
    CASE
        WHEN so.second_purchase_ts IS NOT NULL
         AND (julianday(so.second_purchase_ts) - julianday(fo.order_purchase_timestamp)) <= 90.0
        THEN 1 ELSE 0
    END AS retained_90d,
    CASE
        WHEN so.second_purchase_ts IS NOT NULL
         AND (julianday(so.second_purchase_ts) - julianday(fo.order_purchase_timestamp)) > 0.0
         AND (julianday(so.second_purchase_ts) - julianday(fo.order_purchase_timestamp)) <= 90.0
        THEN 1 ELSE 0
    END AS retained_90d_strict,
    CASE
        WHEN so.second_purchase_ts IS NOT NULL
        THEN ROUND(julianday(so.second_purchase_ts) - julianday(fo.order_purchase_timestamp), 2)
        ELSE NULL
    END AS days_to_second_order,
    fo.delivery_time_days,
    fo.delivery_delay_days,
    fo.is_late_delivery,
    fo.review_score,
    fo.has_review,
    fo.items_revenue_brl AS first_order_revenue_brl,
    fo.freight_value_brl AS first_order_freight_brl,
    fo.item_count AS first_order_item_count,
    fo.primary_payment_type,
    COALESCE(fc.first_category_en, 'unknown') AS first_category_en,
    dc.customer_state
FROM fact_orders fo
JOIN dim_customer dc ON fo.customer_unique_id = dc.customer_unique_id
LEFT JOIN second_ord so ON fo.customer_unique_id = so.customer_unique_id
LEFT JOIN first_category fc ON fo.order_id = fc.order_id
WHERE fo.order_status = 'delivered'
  AND fo.delivered_order_seq = 1;

CREATE INDEX idx_mart_first_features_cust ON mart_first_order_features(customer_unique_id);
