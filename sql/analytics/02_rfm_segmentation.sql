-- Receives: fact_orders (order_status = 'delivered') and dim_customer
-- Returns (Grain):
--   1. mart_rfm_customers — 1 row per delivered customer_unique_id with R/F/M values, scores, and segment
--   2. mart_rfm_segment_summary — 1 row per rfm_segment summing to 100% of delivered customers & revenue
-- Steps (Plain English):
--   1. Compute recency_days vs. max delivered purchase_date, delivered order frequency, and item revenue.
--   2. Score R (NTILE 5, 5 = most recent), F (business tiers 1/2/3+ because ~97% have F=1), and M (NTILE 5).
--   3. Assign each customer to 1 of 7 mutually exclusive business segments and aggregate summary metrics.

DROP TABLE IF EXISTS mart_rfm_customers;
CREATE TABLE mart_rfm_customers AS
WITH ref AS (
    SELECT MAX(purchase_date) AS ref_date
    FROM fact_orders
    WHERE order_status = 'delivered'
),
cust_agg AS (
    SELECT
        fo.customer_unique_id,
        MAX(fo.purchase_date) AS last_delivered_date,
        ROUND(julianday((SELECT ref_date FROM ref)) - julianday(MAX(fo.purchase_date)), 1) AS recency_days,
        COUNT(DISTINCT fo.order_id) AS frequency,
        ROUND(SUM(fo.items_revenue_brl), 2) AS monetary_brl
    FROM fact_orders fo
    WHERE fo.order_status = 'delivered'
    GROUP BY fo.customer_unique_id
),
scored AS (
    SELECT
        customer_unique_id,
        last_delivered_date,
        recency_days,
        frequency,
        monetary_brl,
        NTILE(5) OVER (ORDER BY recency_days DESC, customer_unique_id ASC) AS r_score,
        CASE
            WHEN frequency >= 3 THEN 3
            WHEN frequency = 2 THEN 2
            ELSE 1
        END AS f_score,
        NTILE(5) OVER (ORDER BY monetary_brl ASC, customer_unique_id ASC) AS m_score
    FROM cust_agg
)
SELECT
    customer_unique_id,
    last_delivered_date,
    recency_days,
    frequency,
    monetary_brl,
    r_score,
    f_score,
    m_score,
    CASE
        WHEN f_score >= 2 AND r_score >= 4 THEN 'Champions'
        WHEN f_score >= 2 AND r_score <= 3 THEN 'Loyal Repeat (Cooling)'
        WHEN f_score = 1 AND r_score >= 4 AND m_score >= 4 THEN 'New High-Value'
        WHEN f_score = 1 AND r_score >= 4 AND m_score <= 3 THEN 'New Standard'
        WHEN f_score = 1 AND r_score = 3 AND m_score >= 4 THEN 'At-Risk High-Value'
        WHEN f_score = 1 AND r_score = 3 AND m_score <= 3 THEN 'Cooling Single-Order'
        ELSE 'Hibernating / Lost'
    END AS rfm_segment
FROM scored;

CREATE INDEX idx_mart_rfm_segment ON mart_rfm_customers(rfm_segment);

DROP TABLE IF EXISTS mart_rfm_segment_summary;
CREATE TABLE mart_rfm_segment_summary AS
WITH base AS (
    SELECT
        rfm_segment,
        COUNT(*) AS customer_count,
        ROUND(SUM(monetary_brl), 2) AS total_revenue_brl,
        ROUND(AVG(monetary_brl), 2) AS avg_revenue_per_customer_brl,
        ROUND(AVG(recency_days), 1) AS avg_recency_days,
        ROUND(AVG(frequency), 3) AS avg_frequency,
        ROUND(100.0 * AVG(CASE WHEN frequency >= 2 THEN 1.0 ELSE 0.0 END), 2) AS repeat_rate_pct
    FROM mart_rfm_customers
    GROUP BY rfm_segment
),
totals AS (
    SELECT
        SUM(customer_count) AS all_customers,
        SUM(total_revenue_brl) AS all_revenue_brl
    FROM base
)
SELECT
    b.rfm_segment,
    b.customer_count,
    ROUND(100.0 * b.customer_count / NULLIF(t.all_customers, 0), 2) AS customer_share_pct,
    b.total_revenue_brl,
    ROUND(100.0 * b.total_revenue_brl / NULLIF(t.all_revenue_brl, 0), 2) AS revenue_share_pct,
    b.avg_revenue_per_customer_brl,
    b.avg_recency_days,
    b.avg_frequency,
    b.repeat_rate_pct
FROM base b
CROSS JOIN totals t
ORDER BY b.total_revenue_brl DESC;
