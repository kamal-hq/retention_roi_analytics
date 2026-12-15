# Phase 4 Segment LTV & Campaign ROI Economics

> **Modeled Scenarios ≠ Observed Facts:** Segment counts, historical revenue, and empirical 2nd+ order AOV are measured from Olist delivered orders. Gross margin % (`30%` baseline), discount %, contact costs, and campaign uplift % are **explicit modeled assumptions** requiring live A/B holdout validation before scaling.

- **Interactive Live-Formula Simulator:** [`reports/campaign_roi_simulator.xlsx`](../reports/campaign_roi_simulator.xlsx)

## 1. Segment Historical Revenue & Modeled LTV

| rfm_segment | customer_count | customer_share_pct | total_revenue_brl | avg_hist_revenue_per_customer_brl | avg_order_value_brl | modeled_hist_ltv_brl | modeled_total_gross_profit_brl |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Hibernating / Lost | 36,352 | 38.94 | 5,075,898.06 | 139.63 | 139.63 | 41.89 | 1,522,769.42 |
| New High-Value | 14,479 | 15.51 | 3,867,446.58 | 267.11 | 267.11 | 80.13 | 1,160,233.97 |
| At-Risk High-Value | 6,934 | 7.43 | 1,730,123.34 | 249.51 | 249.51 | 74.85 | 519,037.00 |
| New Standard | 21,662 | 23.20 | 1,202,693.89 | 55.52 | 55.52 | 16.66 | 360,808.17 |
| Cooling Single-Order | 11,130 | 11.92 | 616,927.49 | 55.43 | 55.43 | 16.63 | 185,078.25 |
| Loyal Repeat (Cooling) | 1,600 | 1.71 | 403,251.00 | 252.03 | 120.91 | 75.61 | 120,975.30 |
| Champions | 1,201 | 1.29 | 325,157.75 | 270.74 | 125.74 | 81.22 | 97,547.32 |

## 2. Campaign ROI Scenarios (Assumed Margin = 30%)

| scenario_id | scenario_name | audience_size | expected_aov_brl | discount_pct | expected_uplift_pp | campaign_cost_brl | incremental_orders | incremental_gross_profit_brl | net_profit_brl | roi_pct | breakeven_uplift_pp | is_profitable |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S1 | New High-Value 2nd-Purchase Trigger | 14,479 | 122.89 | 5.00 | 1.50 | 4,171.85 | 217.19 | 6,672.47 | 2,500.62 | 59.94 | 0.938 | Yes |
| S2 | High-Propensity Category Cross-Sell | 11,898 | 122.89 | 8.00 | 2.00 | 4,379.60 | 237.96 | 6,433.44 | 2,053.84 | 46.90 | 1.36 | Yes |
| S3 | Cooling Repeat-Buyer Win-Back | 1,600 | 122.89 | 10.00 | 4.00 | 2,700.00 | 64.00 | 1,572.99 | -1,127.01 | -41.74 | 6.87 | No |
| S4 | Late-Delivery Service Recovery | 4,038 | 122.89 | 15.00 | 2.00 | 3,519.00 | 80.76 | 1,488.69 | -2,030.31 | -57.70 | 4.73 | No |

## 3. Sensitivity Matrix — Scenario S1 Net Profit (BRL)

| Uplift \ Margin | 20% margin | 25% margin | 30% margin | 35% margin | 40% margin |
| --- | --- | --- | --- | --- | --- |
| 0.50% uplift | -2,837.36 | -2,392.53 | -1,947.69 | -1,502.86 | -1,058.03 |
| 1.00% uplift | -1,502.86 | -613.20 | 276.46 | 1,166.12 | 2,055.79 |
| 1.50% uplift | -168.37 | 1,166.12 | 2,500.62 | 3,835.11 | 5,169.60 |
| 2.00% uplift | 1,166.12 | 2,945.45 | 4,724.77 | 6,504.10 | 8,283.42 |
| 3.00% uplift | 3,835.11 | 6,504.10 | 9,173.08 | 11,842.07 | 14,511.06 |

## 4. Break-Even Takeaways for Phase 5 Decision Memo

1. **Low-cost CRM triggers have forgiving break-even bars:** In S1 (`N=14,479`), break-even uplift is **0.94 pp** (at `30%` margin and `5%` discount).
2. **Margin-discount spread dominates ROI:** Heavy discounting (`15%` in S4) compresses contribution per order to `R$ 18.43`, raising break-even uplift to **4.73 pp**—so preventing late deliveries beats post-hoc deep discounts.
3. **Small audiences magnify fixed overhead:** Because S3 targets only `1,600` customers, fixed setup cost (`R$ 1,500`) pushes break-even uplift to **6.87 pp**—requiring automated shared tooling to pay off.
