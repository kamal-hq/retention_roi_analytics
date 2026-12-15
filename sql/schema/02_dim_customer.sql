-- Receives: stg_customers (customer_id -> customer_unique_id, address) and stg_orders (timestamps, order_status)
-- Returns (Grain): dim_customer — 1 row per unique person (customer_unique_id)
-- Steps (Plain English):
--   1. Rank each customer_unique_id's addresses by latest order purchase timestamp (tie-broken by order_id DESC)
--      so the 252 multi-address customers get one deterministic location.
--   2. Aggregate first order date, first delivered date, cohort month (YYYY-MM), total orders, and delivered orders.
--   3. Flag repeat delivered customers (total_orders_delivered >= 2) as is_repeat_delivered = 1.

CREATE TABLE dim_customer (
    customer_unique_id TEXT PRIMARY KEY,
    customer_zip_code_prefix TEXT,
    customer_city TEXT,
    customer_state TEXT,
    first_order_date TEXT,
    first_delivered_date TEXT,
    first_delivered_cohort_month TEXT,
    total_orders_all INTEGER NOT NULL,
    total_orders_delivered INTEGER NOT NULL,
    is_repeat_delivered INTEGER NOT NULL
);

WITH ranked_addresses AS (
    SELECT
        c.customer_unique_id,
        CAST(c.customer_zip_code_prefix AS TEXT) AS customer_zip_code_prefix,
        c.customer_city,
        c.customer_state,
        ROW_NUMBER() OVER (
            PARTITION BY c.customer_unique_id
            ORDER BY COALESCE(o.order_purchase_timestamp, '') DESC, COALESCE(o.order_id, '') DESC
        ) AS rn
    FROM stg_customers c
    LEFT JOIN stg_orders o ON c.customer_id = o.customer_id
),
latest_address AS (
    SELECT
        customer_unique_id,
        customer_zip_code_prefix,
        customer_city,
        customer_state
    FROM ranked_addresses
    WHERE rn = 1
),
customer_orders AS (
    SELECT
        c.customer_unique_id,
        MIN(substr(o.order_purchase_timestamp, 1, 10)) AS first_order_date,
        MIN(
            CASE
                WHEN o.order_status = 'delivered'
                THEN substr(o.order_purchase_timestamp, 1, 10)
            END
        ) AS first_delivered_date,
        COUNT(DISTINCT o.order_id) AS total_orders_all,
        COUNT(
            DISTINCT CASE
                WHEN o.order_status = 'delivered' THEN o.order_id
            END
        ) AS total_orders_delivered
    FROM stg_customers c
    LEFT JOIN stg_orders o ON c.customer_id = o.customer_id
    GROUP BY c.customer_unique_id
)
INSERT INTO dim_customer (
    customer_unique_id,
    customer_zip_code_prefix,
    customer_city,
    customer_state,
    first_order_date,
    first_delivered_date,
    first_delivered_cohort_month,
    total_orders_all,
    total_orders_delivered,
    is_repeat_delivered
)
SELECT
    co.customer_unique_id,
    la.customer_zip_code_prefix,
    la.customer_city,
    la.customer_state,
    co.first_order_date,
    co.first_delivered_date,
    CASE
        WHEN co.first_delivered_date IS NOT NULL THEN substr(co.first_delivered_date, 1, 7)
        ELSE NULL
    END AS first_delivered_cohort_month,
    co.total_orders_all,
    co.total_orders_delivered,
    CASE WHEN co.total_orders_delivered >= 2 THEN 1 ELSE 0 END AS is_repeat_delivered
FROM customer_orders co
JOIN latest_address la ON co.customer_unique_id = la.customer_unique_id;
