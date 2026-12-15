-- Receives: stg_sellers
-- Returns (Grain): dim_seller — 1 row per seller_id
-- Steps (Plain English):
--   1. Copy seller attributes from staging with explicit types and primary key constraint.

CREATE TABLE dim_seller (
    seller_id TEXT PRIMARY KEY,
    seller_zip_code_prefix TEXT,
    seller_city TEXT,
    seller_state TEXT
);

INSERT INTO dim_seller (
    seller_id,
    seller_zip_code_prefix,
    seller_city,
    seller_state
)
SELECT
    seller_id,
    CAST(seller_zip_code_prefix AS TEXT) AS seller_zip_code_prefix,
    seller_city,
    seller_state
FROM stg_sellers;
