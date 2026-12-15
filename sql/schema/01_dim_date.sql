-- Receives: stg_orders (order_purchase_timestamp, order_delivered_customer_date, order_estimated_delivery_date)
-- Returns (Grain): dim_date — 1 row per calendar date (YYYY-MM-DD) spanning min to max order/delivery dates
-- Steps (Plain English):
--   1. Find the earliest and latest non-null YYYY-MM-DD dates across purchase, delivered, and estimated timestamps.
--   2. Generate a contiguous calendar series from min_date to max_date via a recursive CTE.
--   3. Derive year, quarter, month, year_month, day_of_month, day_of_week, and is_weekend attributes.

CREATE TABLE dim_date (
    date_key TEXT PRIMARY KEY,
    year INTEGER NOT NULL,
    quarter INTEGER NOT NULL,
    month INTEGER NOT NULL,
    year_month TEXT NOT NULL,
    day_of_month INTEGER NOT NULL,
    day_of_week INTEGER NOT NULL,
    is_weekend INTEGER NOT NULL
);

WITH RECURSIVE
all_dates AS (
    SELECT substr(order_purchase_timestamp, 1, 10) AS d
    FROM stg_orders
    WHERE order_purchase_timestamp IS NOT NULL
    UNION ALL
    SELECT substr(order_delivered_customer_date, 1, 10) AS d
    FROM stg_orders
    WHERE order_delivered_customer_date IS NOT NULL
    UNION ALL
    SELECT substr(order_estimated_delivery_date, 1, 10) AS d
    FROM stg_orders
    WHERE order_estimated_delivery_date IS NOT NULL
),
bounds AS (
    SELECT MIN(d) AS min_date, MAX(d) AS max_date
    FROM all_dates
    WHERE length(d) = 10
),
calendar(d) AS (
    SELECT min_date FROM bounds WHERE min_date IS NOT NULL
    UNION ALL
    SELECT date(d, '+1 day')
    FROM calendar, bounds
    WHERE d < bounds.max_date
)
INSERT INTO dim_date (
    date_key,
    year,
    quarter,
    month,
    year_month,
    day_of_month,
    day_of_week,
    is_weekend
)
SELECT
    d AS date_key,
    CAST(strftime('%Y', d) AS INTEGER) AS year,
    ((CAST(strftime('%m', d) AS INTEGER) - 1) / 3) + 1 AS quarter,
    CAST(strftime('%m', d) AS INTEGER) AS month,
    strftime('%Y-%m', d) AS year_month,
    CAST(strftime('%d', d) AS INTEGER) AS day_of_month,
    CAST(strftime('%w', d) AS INTEGER) AS day_of_week,
    CASE WHEN CAST(strftime('%w', d) AS INTEGER) IN (0, 6) THEN 1 ELSE 0 END AS is_weekend
FROM calendar;
