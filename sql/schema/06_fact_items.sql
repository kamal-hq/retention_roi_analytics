-- Receives: stg_order_items and fact_orders (joined for customer_unique_id, purchase_date, order_status)
-- Returns (Grain): fact_items — 1 row per (order_id, order_item_id)
-- Steps (Plain English):
--   1. Join stg_order_items to fact_orders on order_id to inherit customer_unique_id, purchase_date, and order_status.
--   2. Preserve exact item price_brl and freight_value_brl, plus gross_item_value_brl = ROUND(price + freight_value, 2).
--   3. Enforce foreign keys to fact_orders, dim_customer, dim_product, dim_seller, and dim_date.

CREATE TABLE fact_items (
    order_id TEXT NOT NULL REFERENCES fact_orders(order_id),
    order_item_id INTEGER NOT NULL,
    customer_unique_id TEXT NOT NULL REFERENCES dim_customer(customer_unique_id),
    product_id TEXT NOT NULL REFERENCES dim_product(product_id),
    seller_id TEXT NOT NULL REFERENCES dim_seller(seller_id),
    purchase_date TEXT REFERENCES dim_date(date_key),
    order_status TEXT NOT NULL,
    shipping_limit_date TEXT,
    price_brl REAL NOT NULL,
    freight_value_brl REAL NOT NULL,
    gross_item_value_brl REAL NOT NULL,
    PRIMARY KEY (order_id, order_item_id)
);

INSERT INTO fact_items (
    order_id,
    order_item_id,
    customer_unique_id,
    product_id,
    seller_id,
    purchase_date,
    order_status,
    shipping_limit_date,
    price_brl,
    freight_value_brl,
    gross_item_value_brl
)
SELECT
    i.order_id,
    CAST(i.order_item_id AS INTEGER) AS order_item_id,
    fo.customer_unique_id,
    i.product_id,
    i.seller_id,
    fo.purchase_date,
    fo.order_status,
    i.shipping_limit_date,
    ROUND(CAST(i.price AS REAL), 2) AS price_brl,
    ROUND(CAST(i.freight_value AS REAL), 2) AS freight_value_brl,
    ROUND(CAST(i.price AS REAL) + CAST(i.freight_value AS REAL), 2) AS gross_item_value_brl
FROM stg_order_items i
JOIN fact_orders fo ON i.order_id = fo.order_id;

CREATE INDEX idx_fact_items_product ON fact_items(product_id);
CREATE INDEX idx_fact_items_customer ON fact_items(customer_unique_id);
CREATE INDEX idx_fact_items_status ON fact_items(order_status);
