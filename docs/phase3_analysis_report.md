# Phase 3 Retention, RFM & Repeat-Purchase Driver Analysis

## 1. Executive KPI Summary (Delivered Orders Scope)

- **Delivered Orders:** 96,478
- **Delivered Unique Customers (`customer_unique_id`):** 93,358
- **Repeat Delivered Customers (>=2 orders):** 2,801 (**3.00%**)
- **Right-Censored 90-Day Eligible Customers** (1st order <= `2018-05-31`): 75,320
  - **Retained within 90 Days (incl. same-day):** 1,714 (**2.28%**)
  - **Retained within 90 Days (strictly > 0 days):** 1,502 (**1.99%**)
- **Same-Day / <24h Repeat Buyers:** 853 (30.5% of repeat customers — likely multi-seller/split checkouts)
- **Delivered Item Revenue (ex-freight):** R$ 13,221,498.11
- **Average Revenue per Delivered Customer:** R$ 141.62

## 2. Cohort Retention Heatmap

Generated cohort retention matrix (Months M+1 to M+12) saved at `reports/figures/cohort_retention_heatmap.png`.

![Cohort Retention Heatmap](../reports/figures/cohort_retention_heatmap.png)

## 3. RFM Segmentation Summary

> **Method Note:** Because ~97% of delivered customers placed exactly 1 order, Frequency uses business tiers (`F=1`, `F=2`, `F=3+`) while Recency and Monetary use `NTILE(5)`.

| rfm_segment | customer_count | customer_share_pct | total_revenue_brl | revenue_share_pct | avg_revenue_per_customer_brl | avg_recency_days | avg_frequency | repeat_rate_pct |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hibernating / Lost | 36,352 | 38.94 | 5,075,898.06 | 38.39 | 139.63 | 394.50 | 1.00 | 0.0000 |
| New High-Value | 14,479 | 15.51 | 3,867,446.58 | 29.25 | 267.11 | 91.20 | 1.00 | 0.0000 |
| At-Risk High-Value | 6,934 | 7.43 | 1,730,123.34 | 13.09 | 249.51 | 219.60 | 1.00 | 0.0000 |
| New Standard | 21,662 | 23.20 | 1,202,693.89 | 9.10 | 55.52 | 89.10 | 1.00 | 0.0000 |
| Cooling Single-Order | 11,130 | 11.92 | 616,927.49 | 4.67 | 55.43 | 219.40 | 1.00 | 0.0000 |
| Loyal Repeat (Cooling) | 1,600 | 1.71 | 403,251.00 | 3.05 | 252.03 | 318.70 | 2.08 | 100.00 |
| Champions | 1,201 | 1.29 | 325,157.75 | 2.46 | 270.74 | 88.10 | 2.15 | 100.00 |

## 4. Second-Purchase Funnel & Reorder Timing

### Lifecycle Funnel

| stage_order | stage_name | customer_count | pct_of_all_customers | pct_of_delivered_customers |
| --- | --- | --- | --- | --- |
| 1 | All Customers (Placed >=1 Order) | 96,096 | 100.00 | 102.93 |
| 2 | 1st Order Delivered | 93,358 | 97.15 | 100.00 |
| 3 | 1st Order Delivered On-Time | 85,745 | 89.23 | 91.85 |
| 4 | 1st Order Positive Review (4-5 Stars) | 73,161 | 76.13 | 78.37 |
| 5 | Placed 2nd Delivered Order (All) | 2,801 | 2.91 | 3.00 |
| 6 | Placed 2nd Delivered Order (>24h / True Repeat) | 1,948 | 2.03 | 2.09 |

### Time Between 1st and 2nd Delivered Order (Repeat Customers)

| bucket_order | timing_bucket | customer_count | share_of_repeats_pct | cumulative_share_pct |
| --- | --- | --- | --- | --- |
| 1 | 1. Within 24h (Split/Same-Day) | 853 | 30.45 | 30.45 |
| 2 | 2. Days 1-30 | 559 | 19.96 | 50.41 |
| 3 | 3. Days 31-90 | 495 | 17.67 | 68.08 |
| 4 | 4. Days 91-180 | 409 | 14.60 | 82.68 |
| 5 | 5. Over 180 Days | 485 | 17.32 | 100.00 |

## 5. Repeat-Purchase Drivers (Logistic Regression)

> **Correlation ≠ Causation:** The logistic regression estimates observational associations with repeat purchase while controlling for observation exposure time (`exposure_months`). These odds ratios do **not** prove causal treatment effects.

- **Model Sample (complete delay & review cases):** 92,735 customers (2,780 repeats; 2.998%)
- **McFadden Pseudo-R²:** 0.0304 | **In-Sample ROC-AUC:** 0.6525 | **Converged:** True

| feature | coef | odds_ratio | ci_low | ci_high | p_value | significant_05 |
| --- | --- | --- | --- | --- | --- | --- |
| is_late_delivery | -0.0072 | 0.9929 | 0.8453 | 1.17 | 0.9305 | 0 |
| review_score | 0.0437 | 1.04 | 1.01 | 1.08 | 0.0088 | 1 |
| log_first_order_revenue | -0.1217 | 0.8854 | 0.8469 | 0.9256 | 0.0000 | 1 |
| first_order_item_count | 0.2197 | 1.25 | 1.18 | 1.31 | 0.0000 | 1 |
| exposure_months | 0.0837 | 1.09 | 1.08 | 1.10 | 0.0000 | 1 |
| cat_bed_bath_table | 0.5448 | 1.72 | 1.53 | 1.94 | 0.0000 | 1 |
| cat_health_beauty | 0.0992 | 1.10 | 0.9541 | 1.28 | 0.1835 | 0 |
| cat_sports_leisure | 0.3761 | 1.46 | 1.27 | 1.67 | 0.0000 | 1 |
| cat_computers_accessories | 0.1132 | 1.12 | 0.9537 | 1.32 | 0.1671 | 0 |
| cat_furniture_decor | 0.4711 | 1.60 | 1.40 | 1.84 | 0.0000 | 1 |
| cat_housewares | -0.0058 | 0.9942 | 0.8327 | 1.19 | 0.9486 | 0 |
| cat_watches_gifts | -0.0252 | 0.9751 | 0.7996 | 1.19 | 0.8033 | 0 |
| cat_telephony | -0.1990 | 0.8195 | 0.6611 | 1.02 | 0.0693 | 0 |

## 6. Churn-Risk Tiers

| churn_risk_tier | customer_count | customer_share_pct | total_revenue_brl | avg_churn_score | repeat_rate_pct |
| --- | --- | --- | --- | --- | --- |
| Low | 513 | 0.5500 | 115,300.10 | 43.60 | 78.36 |
| Medium | 15,314 | 16.40 | 2,153,115.61 | 59.60 | 3.32 |
| High | 13,108 | 14.04 | 2,122,426.05 | 78.50 | 14.42 |
| Very High | 64,423 | 69.01 | 8,830,656.35 | 97.10 | 0.0000 |
