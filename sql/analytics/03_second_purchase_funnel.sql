-- Receives: dim_customer and fact_orders
-- Returns (Grain):
--   1. mart_second_purchase_funnel — 6 ordered lifecycle stages from all customers to true (>24h) repeat buyers
--   2. mart_reorder_timing_buckets — distribution of time-to-2nd-delivered-order across 5 timing buckets
-- Steps (Plain English):
--   1. Capture each customer's 1st delivered order quality (on-time, positive review) and 2nd order timestamp.
--   2. Build the 6-stage funnel with conversion percentages vs. all customers and vs. delivered customers.
--   3. Bucket repeat buyers by days elapsed between 1st and 2nd delivered order, highlighting <24h split orders.

DROP TABLE IF EXISTS mart_second_purchase_funnel;
CREATE TABLE mart_second_purchase_funnel AS
WITH cust_base AS (
    SELECT COUNT(*) AS all_customers
    FROM dim_customer
),
delivered_base AS (
    SELECT COUNT(*) AS delivered_customers
    FROM dim_customer
    WHERE total_orders_delivered >= 1
),
seq_pair AS (
    SELECT
        customer_unique_id,
        MAX(CASE WHEN delivered_order_seq = 1 THEN order_purchase_timestamp END) AS t1,
        MAX(CASE WHEN delivered_order_seq = 2 THEN order_purchase_timestamp END) AS t2,
        MAX(CASE WHEN delivered_order_seq = 1 THEN is_late_delivery END) AS first_is_late,
        MAX(CASE WHEN delivered_order_seq = 1 THEN review_score END) AS first_review_score
    FROM fact_orders
    WHERE order_status = 'delivered' AND delivered_order_seq IN (1, 2)
    GROUP BY customer_unique_id
),
stages AS (
    SELECT
        1 AS stage_order,
        'All Customers (Placed >=1 Order)' AS stage_name,
        (SELECT all_customers FROM cust_base) AS customer_count
    UNION ALL
    SELECT
        2 AS stage_order,
        '1st Order Delivered' AS stage_name,
        COUNT(*) AS customer_count
    FROM seq_pair
    UNION ALL
    SELECT
        3 AS stage_order,
        '1st Order Delivered On-Time' AS stage_name,
        SUM(CASE WHEN first_is_late = 0 THEN 1 ELSE 0 END) AS customer_count
    FROM seq_pair
    UNION ALL
    SELECT
        4 AS stage_order,
        '1st Order Positive Review (4-5 Stars)' AS stage_name,
        SUM(CASE WHEN first_review_score >= 4 THEN 1 ELSE 0 END) AS customer_count
    FROM seq_pair
    UNION ALL
    SELECT
        5 AS stage_order,
        'Placed 2nd Delivered Order (All)' AS stage_name,
        SUM(CASE WHEN t2 IS NOT NULL THEN 1 ELSE 0 END) AS customer_count
    FROM seq_pair
    UNION ALL
    SELECT
        6 AS stage_order,
        'Placed 2nd Delivered Order (>24h / True Repeat)' AS stage_name,
        SUM(CASE WHEN t2 IS NOT NULL AND (julianday(t2) - julianday(t1)) >= 1.0 THEN 1 ELSE 0 END) AS customer_count
    FROM seq_pair
)
SELECT
    s.stage_order,
    s.stage_name,
    COALESCE(s.customer_count, 0) AS customer_count,
    ROUND(100.0 * COALESCE(s.customer_count, 0) / NULLIF(cb.all_customers, 0), 2) AS pct_of_all_customers,
    ROUND(100.0 * COALESCE(s.customer_count, 0) / NULLIF(db.delivered_customers, 0), 2) AS pct_of_delivered_customers
FROM stages s
CROSS JOIN cust_base cb
CROSS JOIN delivered_base db
ORDER BY s.stage_order;

DROP TABLE IF EXISTS mart_reorder_timing_buckets;
CREATE TABLE mart_reorder_timing_buckets AS
WITH seq_pair AS (
    SELECT
        customer_unique_id,
        MAX(CASE WHEN delivered_order_seq = 1 THEN order_purchase_timestamp END) AS t1,
        MAX(CASE WHEN delivered_order_seq = 2 THEN order_purchase_timestamp END) AS t2
    FROM fact_orders
    WHERE order_status = 'delivered' AND delivered_order_seq IN (1, 2)
    GROUP BY customer_unique_id
    HAVING t2 IS NOT NULL
),
bucketed AS (
    SELECT
        CASE
            WHEN (julianday(t2) - julianday(t1)) < 1.0 THEN 1
            WHEN (julianday(t2) - julianday(t1)) <= 30.0 THEN 2
            WHEN (julianday(t2) - julianday(t1)) <= 90.0 THEN 3
            WHEN (julianday(t2) - julianday(t1)) <= 180.0 THEN 4
            ELSE 5
        END AS bucket_order,
        CASE
            WHEN (julianday(t2) - julianday(t1)) < 1.0 THEN '1. Within 24h (Split/Same-Day)'
            WHEN (julianday(t2) - julianday(t1)) <= 30.0 THEN '2. Days 1-30'
            WHEN (julianday(t2) - julianday(t1)) <= 90.0 THEN '3. Days 31-90'
            WHEN (julianday(t2) - julianday(t1)) <= 180.0 THEN '4. Days 91-180'
            ELSE '5. Over 180 Days'
        END AS timing_bucket,
        COUNT(*) AS customer_count
    FROM seq_pair
    GROUP BY bucket_order, timing_bucket
),
total_repeats AS (
    SELECT SUM(customer_count) AS total_cnt FROM bucketed
)
SELECT
    b.bucket_order,
    b.timing_bucket,
    b.customer_count,
    ROUND(100.0 * b.customer_count / NULLIF(tr.total_cnt, 0), 2) AS share_of_repeats_pct,
    ROUND(
        100.0 * SUM(b.customer_count) OVER (ORDER BY b.bucket_order) / NULLIF(tr.total_cnt, 0),
        2
    ) AS cumulative_share_pct
FROM bucketed b
CROSS JOIN total_repeats tr
ORDER BY b.bucket_order;
