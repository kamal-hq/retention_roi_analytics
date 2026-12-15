-- Receives: fact_orders (order_status = 'delivered') and dim_customer (first_delivered_cohort_month)
-- Returns (Grain):
--   1. mart_cohort_retention — 1 row per (cohort_month, month_offset) for month_offset 0..12
--   2. mart_kpi_summary — 1 executive summary row with overall repeat rate & right-censored 90-day retention
-- Steps (Plain English):
--   1. Compute each cohort's initial delivered customer count (month 0 size).
--   2. Measure active delivered customers at month offsets 0..12 relative to their first delivered cohort month.
--   3. Compute executive KPIs using the dataset's max delivered timestamp minus 90 days as the right-censoring cutoff.

DROP TABLE IF EXISTS mart_cohort_retention;
CREATE TABLE mart_cohort_retention AS
WITH cohort_sizes AS (
    SELECT
        first_delivered_cohort_month AS cohort_month,
        COUNT(*) AS cohort_size
    FROM dim_customer
    WHERE total_orders_delivered >= 1
      AND first_delivered_cohort_month IS NOT NULL
    GROUP BY first_delivered_cohort_month
),
customer_activity AS (
    SELECT DISTINCT
        dc.first_delivered_cohort_month AS cohort_month,
        fo.customer_unique_id,
        ((CAST(strftime('%Y', fo.purchase_date) AS INTEGER)
            - CAST(substr(dc.first_delivered_cohort_month, 1, 4) AS INTEGER)) * 12)
        + (CAST(strftime('%m', fo.purchase_date) AS INTEGER)
            - CAST(substr(dc.first_delivered_cohort_month, 6, 2) AS INTEGER)) AS month_offset
    FROM fact_orders fo
    JOIN dim_customer dc
        ON fo.customer_unique_id = dc.customer_unique_id
    WHERE fo.order_status = 'delivered'
      AND dc.first_delivered_cohort_month IS NOT NULL
),
cohort_counts AS (
    SELECT
        cohort_month,
        month_offset,
        COUNT(DISTINCT customer_unique_id) AS retained_customers
    FROM customer_activity
    WHERE month_offset BETWEEN 0 AND 12
    GROUP BY cohort_month, month_offset
)
SELECT
    cc.cohort_month,
    cc.month_offset,
    cs.cohort_size,
    cc.retained_customers,
    ROUND(100.0 * cc.retained_customers / NULLIF(cs.cohort_size, 0), 3) AS retention_rate_pct
FROM cohort_counts cc
JOIN cohort_sizes cs
    ON cc.cohort_month = cs.cohort_month
ORDER BY cc.cohort_month, cc.month_offset;

DROP TABLE IF EXISTS mart_kpi_summary;
CREATE TABLE mart_kpi_summary AS
WITH max_deliv AS (
    SELECT
        MAX(order_purchase_timestamp) AS max_delivered_ts,
        MAX(purchase_date) AS max_delivered_date
    FROM fact_orders
    WHERE order_status = 'delivered'
),
cust_seq AS (
    SELECT
        fo.customer_unique_id,
        MAX(CASE WHEN fo.delivered_order_seq = 1 THEN fo.order_purchase_timestamp END) AS t1,
        MAX(CASE WHEN fo.delivered_order_seq = 2 THEN fo.order_purchase_timestamp END) AS t2,
        SUM(fo.items_revenue_brl) AS cust_revenue_brl,
        COUNT(*) AS delivered_orders_cnt
    FROM fact_orders fo
    WHERE fo.order_status = 'delivered'
    GROUP BY fo.customer_unique_id
)
SELECT
    (SELECT max_delivered_date FROM max_deliv) AS max_delivered_date,
    date((SELECT max_delivered_ts FROM max_deliv), '-90 days') AS cohort_90d_cutoff_date,
    SUM(cs.delivered_orders_cnt) AS delivered_orders,
    COUNT(*) AS delivered_unique_customers,
    SUM(CASE WHEN cs.delivered_orders_cnt >= 2 THEN 1 ELSE 0 END) AS repeat_customers_delivered,
    ROUND(
        100.0 * SUM(CASE WHEN cs.delivered_orders_cnt >= 2 THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0),
        3
    ) AS repeat_purchase_rate_pct,
    SUM(
        CASE WHEN cs.t1 <= datetime((SELECT max_delivered_ts FROM max_deliv), '-90 days') THEN 1 ELSE 0 END
    ) AS eligible_90d_customers,
    SUM(
        CASE
            WHEN cs.t1 <= datetime((SELECT max_delivered_ts FROM max_deliv), '-90 days')
             AND cs.t2 IS NOT NULL
             AND (julianday(cs.t2) - julianday(cs.t1)) <= 90.0
            THEN 1 ELSE 0
        END
    ) AS retained_90d_incl_same_day,
    ROUND(
        100.0 * SUM(
            CASE
                WHEN cs.t1 <= datetime((SELECT max_delivered_ts FROM max_deliv), '-90 days')
                 AND cs.t2 IS NOT NULL
                 AND (julianday(cs.t2) - julianday(cs.t1)) <= 90.0
                THEN 1 ELSE 0
            END
        ) / NULLIF(
            SUM(CASE WHEN cs.t1 <= datetime((SELECT max_delivered_ts FROM max_deliv), '-90 days') THEN 1 ELSE 0 END),
            0
        ),
        3
    ) AS retention_90d_incl_same_day_pct,
    SUM(
        CASE
            WHEN cs.t1 <= datetime((SELECT max_delivered_ts FROM max_deliv), '-90 days')
             AND cs.t2 IS NOT NULL
             AND (julianday(cs.t2) - julianday(cs.t1)) > 0.0
             AND (julianday(cs.t2) - julianday(cs.t1)) <= 90.0
            THEN 1 ELSE 0
        END
    ) AS retained_90d_strict_gt0,
    ROUND(
        100.0 * SUM(
            CASE
                WHEN cs.t1 <= datetime((SELECT max_delivered_ts FROM max_deliv), '-90 days')
                 AND cs.t2 IS NOT NULL
                 AND (julianday(cs.t2) - julianday(cs.t1)) > 0.0
                 AND (julianday(cs.t2) - julianday(cs.t1)) <= 90.0
                THEN 1 ELSE 0
            END
        ) / NULLIF(
            SUM(CASE WHEN cs.t1 <= datetime((SELECT max_delivered_ts FROM max_deliv), '-90 days') THEN 1 ELSE 0 END),
            0
        ),
        3
    ) AS retention_90d_strict_gt0_pct,
    SUM(
        CASE WHEN cs.t2 IS NOT NULL AND (julianday(cs.t2) - julianday(cs.t1)) < 1.0 THEN 1 ELSE 0 END
    ) AS repeat_within_24h_customers,
    ROUND(SUM(cs.cust_revenue_brl), 2) AS delivered_item_revenue_brl,
    ROUND(SUM(cs.cust_revenue_brl) / NULLIF(COUNT(*), 0), 2) AS revenue_per_customer_brl
FROM cust_seq cs;
