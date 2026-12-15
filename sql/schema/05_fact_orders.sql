-- Receives: stg_orders, stg_customers, stg_order_items, stg_order_payments, stg_order_reviews
-- Returns (Grain): fact_orders — 1 row per order_id (all raw orders retained; KPIs filter order_status = 'delivered')
-- Steps (Plain English):
--   1. Aggregate stg_order_items to order grain (item_count, items_revenue_brl, freight_value_brl).
--   2. Aggregate stg_order_payments to order grain (payment_value_brl, payment_count, max_installments) and
--      pick primary_payment_type from highest payment_value (tie-broken by payment_sequential ASC).
--   3. Deduplicate stg_order_reviews to 1 latest review per order_id to prevent fan-out.
--   4. Compute delivered_order_seq across delivered orders per customer_unique_id and delivery delay flags.

CREATE TABLE fact_orders (
    order_id TEXT PRIMARY KEY,
    customer_unique_id TEXT NOT NULL REFERENCES dim_customer(customer_unique_id),
    customer_id TEXT NOT NULL,
    order_status TEXT NOT NULL,
    purchase_date TEXT REFERENCES dim_date(date_key),
    order_purchase_timestamp TEXT,
    order_approved_at TEXT,
    order_delivered_carrier_date TEXT,
    order_delivered_customer_date TEXT,
    order_estimated_delivery_date TEXT,
    delivery_time_days REAL,
    delivery_delay_days REAL,
    is_late_delivery INTEGER,
    item_count INTEGER NOT NULL,
    items_revenue_brl REAL NOT NULL,
    freight_value_brl REAL NOT NULL,
    gross_order_value_brl REAL NOT NULL,
    payment_value_brl REAL NOT NULL,
    payment_count INTEGER NOT NULL,
    primary_payment_type TEXT,
    max_installments INTEGER,
    review_score INTEGER,
    has_review INTEGER NOT NULL,
    delivered_order_seq INTEGER
);

WITH item_agg AS (
    SELECT
        order_id,
        COUNT(*) AS item_count,
        SUM(price) AS items_revenue_brl,
        SUM(freight_value) AS freight_value_brl
    FROM stg_order_items
    GROUP BY order_id
),
payment_agg AS (
    SELECT
        order_id,
        SUM(payment_value) AS payment_value_brl,
        COUNT(*) AS payment_count,
        MAX(payment_installments) AS max_installments
    FROM stg_order_payments
    GROUP BY order_id
),
ranked_payments AS (
    SELECT
        order_id,
        payment_type,
        ROW_NUMBER() OVER (
            PARTITION BY order_id
            ORDER BY payment_value DESC, payment_sequential ASC
        ) AS rn
    FROM stg_order_payments
),
primary_payment AS (
    SELECT order_id, payment_type AS primary_payment_type
    FROM ranked_payments
    WHERE rn = 1
),
ranked_reviews AS (
    SELECT
        order_id,
        review_score,
        ROW_NUMBER() OVER (
            PARTITION BY order_id
            ORDER BY COALESCE(review_answer_timestamp, '') DESC,
                     COALESCE(review_creation_date, '') DESC,
                     review_id DESC
        ) AS rn
    FROM stg_order_reviews
),
latest_review AS (
    SELECT order_id, CAST(review_score AS INTEGER) AS review_score
    FROM ranked_reviews
    WHERE rn = 1
),
delivered_seq AS (
    SELECT
        o.order_id,
        ROW_NUMBER() OVER (
            PARTITION BY c.customer_unique_id
            ORDER BY COALESCE(o.order_purchase_timestamp, '') ASC, o.order_id ASC
        ) AS delivered_order_seq
    FROM stg_orders o
    JOIN stg_customers c ON o.customer_id = c.customer_id
    WHERE o.order_status = 'delivered'
)
INSERT INTO fact_orders (
    order_id,
    customer_unique_id,
    customer_id,
    order_status,
    purchase_date,
    order_purchase_timestamp,
    order_approved_at,
    order_delivered_carrier_date,
    order_delivered_customer_date,
    order_estimated_delivery_date,
    delivery_time_days,
    delivery_delay_days,
    is_late_delivery,
    item_count,
    items_revenue_brl,
    freight_value_brl,
    gross_order_value_brl,
    payment_value_brl,
    payment_count,
    primary_payment_type,
    max_installments,
    review_score,
    has_review,
    delivered_order_seq
)
SELECT
    o.order_id,
    c.customer_unique_id,
    o.customer_id,
    o.order_status,
    substr(o.order_purchase_timestamp, 1, 10) AS purchase_date,
    o.order_purchase_timestamp,
    o.order_approved_at,
    o.order_delivered_carrier_date,
    o.order_delivered_customer_date,
    o.order_estimated_delivery_date,
    CASE
        WHEN o.order_status = 'delivered'
             AND o.order_delivered_customer_date IS NOT NULL
             AND o.order_purchase_timestamp IS NOT NULL
        THEN ROUND(julianday(o.order_delivered_customer_date) - julianday(o.order_purchase_timestamp), 2)
        ELSE NULL
    END AS delivery_time_days,
    CASE
        WHEN o.order_status = 'delivered'
             AND o.order_delivered_customer_date IS NOT NULL
             AND o.order_estimated_delivery_date IS NOT NULL
        THEN ROUND(julianday(o.order_delivered_customer_date) - julianday(o.order_estimated_delivery_date), 2)
        ELSE NULL
    END AS delivery_delay_days,
    CASE
        WHEN o.order_status = 'delivered'
             AND o.order_delivered_customer_date IS NOT NULL
             AND o.order_estimated_delivery_date IS NOT NULL
        THEN CASE
            WHEN (julianday(o.order_delivered_customer_date) - julianday(o.order_estimated_delivery_date)) > 0
            THEN 1
            ELSE 0
        END
        ELSE NULL
    END AS is_late_delivery,
    COALESCE(ia.item_count, 0) AS item_count,
    ROUND(COALESCE(ia.items_revenue_brl, 0.0), 2) AS items_revenue_brl,
    ROUND(COALESCE(ia.freight_value_brl, 0.0), 2) AS freight_value_brl,
    ROUND(COALESCE(ia.items_revenue_brl, 0.0) + COALESCE(ia.freight_value_brl, 0.0), 2) AS gross_order_value_brl,
    ROUND(COALESCE(pa.payment_value_brl, 0.0), 2) AS payment_value_brl,
    COALESCE(pa.payment_count, 0) AS payment_count,
    pp.primary_payment_type,
    CAST(pa.max_installments AS INTEGER) AS max_installments,
    lr.review_score,
    CASE WHEN lr.review_score IS NOT NULL THEN 1 ELSE 0 END AS has_review,
    ds.delivered_order_seq
FROM stg_orders o
JOIN stg_customers c ON o.customer_id = c.customer_id
LEFT JOIN item_agg ia ON o.order_id = ia.order_id
LEFT JOIN payment_agg pa ON o.order_id = pa.order_id
LEFT JOIN primary_payment pp ON o.order_id = pp.order_id
LEFT JOIN latest_review lr ON o.order_id = lr.order_id
LEFT JOIN delivered_seq ds ON o.order_id = ds.order_id;

CREATE INDEX idx_fact_orders_customer ON fact_orders(customer_unique_id);
CREATE INDEX idx_fact_orders_status_date ON fact_orders(order_status, purchase_date);
