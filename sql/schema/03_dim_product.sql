-- Receives: stg_products and stg_category_translation
-- Returns (Grain): dim_product — 1 row per product_id with normalized English categories and fixed column names
-- Steps (Plain English):
--   1. Left-join stg_products to stg_category_translation on product_category_name.
--   2. Map NULL/blank categories to 'unknown' and explicitly translate the two unmapped Portuguese categories
--      ('pc_gamer' -> 'pc_gamer', 'portateis_cozinha_e_preparadores_de_alimentos' -> 'small_kitchen_appliances').
--   3. Rename Olist's 'lenght' typos to clean length columns.

CREATE TABLE dim_product (
    product_id TEXT PRIMARY KEY,
    product_category_pt TEXT NOT NULL,
    product_category_en TEXT NOT NULL,
    product_name_length INTEGER,
    product_description_length INTEGER,
    product_photos_qty INTEGER,
    product_weight_g REAL,
    product_length_cm REAL,
    product_height_cm REAL,
    product_width_cm REAL
);

INSERT INTO dim_product (
    product_id,
    product_category_pt,
    product_category_en,
    product_name_length,
    product_description_length,
    product_photos_qty,
    product_weight_g,
    product_length_cm,
    product_height_cm,
    product_width_cm
)
SELECT
    p.product_id,
    COALESCE(NULLIF(TRIM(p.product_category_name), ''), 'unknown') AS product_category_pt,
    CASE
        WHEN p.product_category_name IS NULL OR TRIM(p.product_category_name) = '' THEN 'unknown'
        WHEN t.product_category_name_english IS NOT NULL THEN t.product_category_name_english
        WHEN p.product_category_name = 'pc_gamer' THEN 'pc_gamer'
        WHEN p.product_category_name = 'portateis_cozinha_e_preparadores_de_alimentos' THEN 'small_kitchen_appliances'
        ELSE p.product_category_name
    END AS product_category_en,
    CAST(p.product_name_lenght AS INTEGER) AS product_name_length,
    CAST(p.product_description_lenght AS INTEGER) AS product_description_length,
    CAST(p.product_photos_qty AS INTEGER) AS product_photos_qty,
    CAST(p.product_weight_g AS REAL) AS product_weight_g,
    CAST(p.product_length_cm AS REAL) AS product_length_cm,
    CAST(p.product_height_cm AS REAL) AS product_height_cm,
    CAST(p.product_width_cm AS REAL) AS product_width_cm
FROM stg_products p
LEFT JOIN stg_category_translation t
    ON p.product_category_name = t.product_category_name;
