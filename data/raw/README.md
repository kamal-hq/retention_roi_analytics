# Raw Dataset Instructions (`data/raw/`)

Raw CSV files are excluded from Git (`.gitignore`) so large source files are not redistributed or committed to version control.

## Download Instructions
1. Download the **Brazilian E-Commerce Public Dataset by Olist** from Kaggle (`olistbr/brazilian-ecommerce`).
2. Extract all **9 CSV files** directly into this folder (`data/raw/`):
   1. `olist_customers_dataset.csv`
   2. `olist_geolocation_dataset.csv`
   3. `olist_order_items_dataset.csv`
   4. `olist_order_payments_dataset.csv`
   5. `olist_order_reviews_dataset.csv`
   6. `olist_orders_dataset.csv`
   7. `olist_products_dataset.csv`
   8. `olist_sellers_dataset.csv`
   9. `product_category_name_translation.csv`
3. Verify files and inspect quality metrics by running from the repo root:
   ```powershell
   python -m src.audit
   python -m src.load_raw
   ```

## License & Attribution
- **Source:** Olist — *Brazilian E-Commerce Public Dataset by Olist* (Kaggle).
- **License:** Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International (**CC BY-NC-SA 4.0**).
- Portfolio and educational analysis is permitted with attribution; commercial redistribution is not permitted under CC BY-NC-SA 4.0.
