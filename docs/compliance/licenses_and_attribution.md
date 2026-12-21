# Licenses & Attribution (`retention_roi_analytics`)

- **Contact:** Muhammad Kamal (`muhammad.kamal.hq@gmail.com`)
- **Effective Date:** 2026-12-20

## 1. Dataset License (`CC BY-NC-SA 4.0`)
- **Source Dataset:** **Brazilian E-Commerce Public Dataset by Olist** (Kaggle: `olistbr/brazilian-ecommerce`).
- **License Applying to Dataset & Derived Data:** **[Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International (`CC BY-NC-SA 4.0`)](https://creativecommons.org/licenses/by-nc-sa/4.0/)**.
  - **Attribution:** Credit Olist and Kaggle (`olistbr/brazilian-ecommerce`) and link to the license.
  - **Non-Commercial (`NC`):** Do not use this dataset or its derived outputs primarily for commercial advantage or monetary compensation.
  - **ShareAlike (`SA`):** Any redistributed derived datasets or visualizations adapting the dataset must remain under `CC BY-NC-SA 4.0` (or compatible terms).
- **Raw Data Excluded:** Raw Olist CSV files (`data/raw/`), local SQLite warehouse (`data/olist.db`), and customer-level CSV exports (`dashboard/exports/`) are **NOT included** in this repository.

## 2. Open-Source Software Dependencies
| Package | License | Role |
| --- | --- | --- |
| `pandas` | BSD-3-Clause | Tabular transforms & SQLite I/O |
| `numpy` | BSD-3-Clause | Numerical calculations |
| `statsmodels` | BSD-3-Clause | Logistic regression driver model |
| `matplotlib` | PSF / Matplotlib | Static figure & heatmap rendering |
| `seaborn` | BSD-3-Clause | Heatmap styling |
| `openpyxl` | MIT | Live-formula Excel ROI simulator |
| `pytest` | MIT | Automated test suite |
| `gitleaks` | MIT | Pre-commit secret scanning hook |
