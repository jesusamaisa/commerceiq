# SQL analyses

## 01_monthly_revenue

**How much do we sell each month?**

Concepts: GROUP BY, FILTER · [query](../../sql/analysis/01_monthly_revenue.sql)

| month | orders | delivered_orders | revenue |
|---|---|---|---|
| 2016-09-01 | 2 | 1 | 279.69 |
| 2016-10-01 | 293 | 265 | 51354.52 |
| 2016-12-01 | 1 | 1 | 19.62 |
| 2017-01-01 | 787 | 750 | 136943.46 |
| 2017-02-01 | 1718 | 1653 | 283561.69 |
| 2017-03-01 | 2617 | 2546 | 425617.96 |
| 2017-04-01 | 2377 | 2303 | 405848.61 |
| 2017-05-01 | 3640 | 3546 | 582710.83 |
| 2017-06-01 | 3205 | 3135 | 499652.24 |
| 2017-07-01 | 3946 | 3872 | 578753.73 |
| 2017-08-01 | 4272 | 4193 | 661903.52 |
| 2017-09-01 | 4227 | 4150 | 717102.72 |

*First 12 of 24 rows.*

## 02_monthly_growth

**How fast is revenue growing month over month?**

Concepts: CTE, LAG, NULLIF · [query](../../sql/analysis/02_monthly_growth.sql)

| month | revenue | previous_revenue | growth_pct |
|---|---|---|---|
| 2017-01-01 | 136943.46 |  |  |
| 2017-02-01 | 283561.69 | 136943.46 | 107.1 |
| 2017-03-01 | 425617.96 | 283561.69 | 50.1 |
| 2017-04-01 | 405848.61 | 425617.96 | -4.6 |
| 2017-05-01 | 582710.83 | 405848.61 | 43.6 |
| 2017-06-01 | 499652.24 | 582710.83 | -14.3 |
| 2017-07-01 | 578753.73 | 499652.24 | 15.8 |
| 2017-08-01 | 661903.52 | 578753.73 | 14.4 |
| 2017-09-01 | 717102.72 | 661903.52 | 8.3 |
| 2017-10-01 | 764756.03 | 717102.72 | 6.6 |
| 2017-11-01 | 1172191.68 | 764756.03 | 53.3 |
| 2017-12-01 | 861526.77 | 1172191.68 | -26.5 |

*First 12 of 20 rows.*

## 03_cumulative_revenue

**How does revenue build up within each year?**

Concepts: running total, PARTITION BY · [query](../../sql/analysis/03_cumulative_revenue.sql)

| month | revenue | revenue_year_to_date |
|---|---|---|
| 2016-09-01 | 279.69 | 279.69 |
| 2016-10-01 | 51354.52 | 51634.21 |
| 2016-12-01 | 19.62 | 51653.83 |
| 2017-01-01 | 136943.46 | 136943.46 |
| 2017-02-01 | 283561.69 | 420505.15 |
| 2017-03-01 | 425617.96 | 846123.11 |
| 2017-04-01 | 405848.61 | 1251971.72 |
| 2017-05-01 | 582710.83 | 1834682.55 |
| 2017-06-01 | 499652.24 | 2334334.79 |
| 2017-07-01 | 578753.73 | 2913088.52 |
| 2017-08-01 | 661903.52 | 3574992.04 |
| 2017-09-01 | 717102.72 | 4292094.76 |

*First 12 of 24 rows.*

## 04_moving_average_sales

**What is the daily sales trend once weekly noise is removed?**

Concepts: date spine, LEFT JOIN, window frame · [query](../../sql/analysis/04_moving_average_sales.sql)

| date_day | orders | orders_ma28 |
|---|---|---|
| 2017-01-01 | 0 |  |
| 2017-01-02 | 0 |  |
| 2017-01-03 | 0 |  |
| 2017-01-04 | 0 |  |
| 2017-01-05 | 32 |  |
| 2017-01-06 | 4 |  |
| 2017-01-07 | 4 |  |
| 2017-01-08 | 6 |  |
| 2017-01-09 | 5 |  |
| 2017-01-10 | 6 |  |
| 2017-01-11 | 11 |  |
| 2017-01-12 | 13 |  |

*First 12 of 608 rows.*

## 05_orders_by_weekday_and_hour

**When do customers buy? (staffing and campaign timing)**

Concepts: EXTRACT, percentage of total with a window over an aggregate · [query](../../sql/analysis/05_orders_by_weekday_and_hour.sql)

| iso_weekday | hour | orders | share_pct |
|---|---|---|---|
| 1 | 0 | 322 | 0.33 |
| 1 | 1 | 134 | 0.14 |
| 1 | 2 | 64 | 0.07 |
| 1 | 3 | 36 | 0.04 |
| 1 | 4 | 21 | 0.02 |
| 1 | 5 | 22 | 0.02 |
| 1 | 6 | 65 | 0.07 |
| 1 | 7 | 159 | 0.16 |
| 1 | 8 | 475 | 0.48 |
| 1 | 9 | 765 | 0.78 |
| 1 | 10 | 1020 | 1.04 |
| 1 | 11 | 1068 | 1.09 |

*First 12 of 168 rows.*

## 06_order_value_distribution

**Is the average order value representative, or pulled up by a few large baskets?**

Concepts: ordered-set aggregates (percentile_cont) · [query](../../sql/analysis/06_order_value_distribution.sql)

| quarter | orders | mean_order_value | median_order_value | p90_order_value |
|---|---|---|---|---|
| 2016-07-01 | 2 | 139.85 | 139.85 | 142.74 |
| 2016-10-01 | 291 | 176.54 | 111.22 | 398.12 |
| 2017-01-01 | 5122 | 165.19 | 103.77 | 327.76 |
| 2017-04-01 | 9222 | 161.38 | 102.28 | 304.00 |
| 2017-07-01 | 12445 | 157.31 | 102.03 | 299.01 |
| 2017-10-01 | 17586 | 159.13 | 105.29 | 308.23 |
| 2018-01-01 | 20979 | 154.16 | 104.85 | 297.50 |
| 2018-04-01 | 19897 | 166.98 | 109.75 | 315.40 |
| 2018-07-01 | 12655 | 160.96 | 105.29 | 298.14 |

## 07_top_products

**Which products bring in the most revenue?**

Concepts: JOIN, ORDER BY, LIMIT · [query](../../sql/analysis/07_top_products.sql)

| product_id | category | units_sold | revenue |
|---|---|---|---|
| bb50f2e236e5eea0100680137654686c | health_beauty | 195 | 63885.00 |
| 6cdd53843498f92890544667809f1595 | health_beauty | 156 | 54730.20 |
| d6160fb7873f184099d9bc95e30376af | computers | 35 | 48899.34 |
| d1c427060a0f73f6b889a5c7c61f2ac4 | computers_accessories | 341 | 46916.51 |
| 99a4788cb24856965c36a24e339b6058 | bed_bath_table | 487 | 42938.66 |
| 3dd2a17168ec895c781a9191c1e95ad7 | computers_accessories | 274 | 41082.60 |
| 25c38557cf793876c5abdd5931f922db | baby | 38 | 38907.32 |
| 5f504b3a1c75b73d6151be81eb05bdc9 | cool_stuff | 63 | 37733.90 |
| 53b36df67ebb7c41585e8d54d6772e08 | watches_gifts | 323 | 37683.42 |
| aca2eb7d00ea1a7b8ebd4e68314663af | furniture_decor | 527 | 37608.90 |
| e0d64dcfaa3b6db5c54ca298ae101d05 | watches_gifts | 194 | 31786.82 |
| d285360f29ac7fd97640bf0baef03de0 | watches_gifts | 123 | 31623.81 |

*First 12 of 20 rows.*

## 08_category_revenue_share

**How much of revenue does each category contribute?**

Concepts: window over an aggregate · [query](../../sql/analysis/08_category_revenue_share.sql)

| category | revenue | revenue_share_pct | mean_price |
|---|---|---|---|
| health_beauty | 1255695.13 | 9.31 | 130.34 |
| watches_gifts | 1198185.21 | 8.88 | 200.70 |
| bed_bath_table | 1035964.06 | 7.68 | 93.36 |
| sports_leisure | 979740.92 | 7.26 | 114.06 |
| computers_accessories | 904322.02 | 6.70 | 116.22 |
| furniture_decor | 727465.05 | 5.39 | 87.67 |
| housewares | 626825.80 | 4.65 | 90.65 |
| cool_stuff | 620770.49 | 4.60 | 164.27 |
| auto | 586585.73 | 4.35 | 139.53 |
| garden_tools | 481009.94 | 3.56 | 111.14 |
| toys | 479808.54 | 3.56 | 117.51 |
| baby | 410312.20 | 3.04 | 134.84 |

*First 12 of 74 rows.*

## 09_category_pareto

**How few categories make up 80% of revenue?**

Concepts: chained CTEs, cumulative share · [query](../../sql/analysis/09_category_pareto.sql)

| position | category | revenue | cumulative_share_pct |
|---|---|---|---|
| 1 | health_beauty | 1255695.13 | 9.3 |
| 2 | watches_gifts | 1198185.21 | 18.2 |
| 3 | bed_bath_table | 1035964.06 | 25.9 |
| 4 | sports_leisure | 979740.92 | 33.1 |
| 5 | computers_accessories | 904322.02 | 39.8 |
| 6 | furniture_decor | 727465.05 | 45.2 |
| 7 | housewares | 626825.80 | 49.9 |
| 8 | cool_stuff | 620770.49 | 54.5 |
| 9 | auto | 586585.73 | 58.8 |
| 10 | garden_tools | 481009.94 | 62.4 |
| 11 | toys | 479808.54 | 65.9 |
| 12 | baby | 410312.20 | 69.0 |

*First 12 of 18 rows.*

## 10_top_categories_per_month

**Which three categories lead each month?**

Concepts: RANK with PARTITION BY, top-N per group · [query](../../sql/analysis/10_top_categories_per_month.sql)

| month | revenue_rank | category | revenue |
|---|---|---|---|
| 2017-01-01 | 1 | furniture_decor | 13521.31 |
| 2017-01-01 | 2 | health_beauty | 12561.32 |
| 2017-01-01 | 3 | sports_leisure | 9717.62 |
| 2017-02-01 | 1 | health_beauty | 22838.79 |
| 2017-02-01 | 2 | furniture_decor | 20955.20 |
| 2017-02-01 | 3 | sports_leisure | 16207.16 |
| 2017-03-01 | 1 | computers_accessories | 28145.60 |
| 2017-03-01 | 2 | sports_leisure | 26849.49 |
| 2017-03-01 | 3 | health_beauty | 25927.35 |
| 2017-04-01 | 1 | bed_bath_table | 24347.69 |
| 2017-04-01 | 2 | sports_leisure | 24293.76 |
| 2017-04-01 | 3 | watches_gifts | 23461.09 |

*First 12 of 60 rows.*

## 11_fastest_growing_categories

**Which categories grew most, comparing the same months of two years?**

Concepts: conditional aggregation, HAVING · [query](../../sql/analysis/11_fastest_growing_categories.sql)

| category | revenue_2017 | revenue_2018 | growth_multiple |
|---|---|---|---|
| baby | 70328.57 | 256086.70 | 3.64 |
| stationery | 37276.56 | 135468.72 | 3.63 |
| watches_gifts | 206284.44 | 708305.95 | 3.43 |
| electronics | 29614.23 | 101000.39 | 3.41 |
| health_beauty | 247457.95 | 770002.81 | 3.11 |
| housewares | 131132.61 | 397688.06 | 3.03 |
| telephony | 60745.02 | 179751.54 | 2.96 |
| musical_instruments | 37431.40 | 107746.08 | 2.88 |
| auto | 128278.06 | 346632.44 | 2.70 |
| pet_shop | 49750.29 | 128053.24 | 2.57 |
| sports_leisure | 224596.75 | 530182.18 | 2.36 |
| computers_accessories | 219638.68 | 502432.09 | 2.29 |

*First 12 of 27 rows.*

## 12_revenue_by_state

**Where are our customers, and how much does freight add to their bill?**

Concepts: GROUP BY, ratio of sums · [query](../../sql/analysis/12_revenue_by_state.sql)

| customer_state | orders | customers | item_revenue | freight_pct_of_items |
|---|---|---|---|---|
| SP | 41127 | 39749 | 5163867.22 | 13.8 |
| RJ | 12698 | 12242 | 1811623.42 | 16.8 |
| MG | 11496 | 11134 | 1573508.20 | 17.1 |
| RS | 5417 | 5234 | 742559.78 | 18.1 |
| PR | 4983 | 4825 | 676883.06 | 17.3 |
| SC | 3600 | 3502 | 518578.28 | 17.2 |
| BA | 3344 | 3244 | 507108.83 | 19.7 |
| DF | 2121 | 2058 | 300886.45 | 16.8 |
| GO | 1998 | 1934 | 287870.46 | 18.3 |
| ES | 2018 | 1950 | 273532.13 | 18.1 |
| PE | 1643 | 1600 | 261739.94 | 22.6 |
| CE | 1323 | 1301 | 226264.06 | 21.3 |

*First 12 of 27 rows.*

## 13_unusual_sales_days

**Which days sold far more than the four weeks before them?**

Concepts: window frame that excludes the current row, subquery in FROM · [query](../../sql/analysis/13_unusual_sales_days.sql)

| date_day | orders | baseline_orders | lift |
|---|---|---|---|
| 2017-11-24 | 1166 | 166.4 | 7.01 |
| 2017-11-25 | 499 | 203.4 | 2.45 |

## 14_revenue_subtotals

**Revenue by year and quarter, with subtotals, in one pass?**

Concepts: ROLLUP, GROUPING · [query](../../sql/analysis/14_revenue_subtotals.sql)

| year | quarter | orders | revenue |
|---|---|---|---|
| 2016 | Q3 | 2 | 279.69 |
| 2016 | Q4 | 294 | 51374.14 |
| 2016 | all quarters | 296 | 51653.83 |
| 2017 | Q1 | 5122 | 846123.11 |
| 2017 | Q2 | 9222 | 1488211.68 |
| 2017 | Q3 | 12445 | 1957759.97 |
| 2017 | Q4 | 17590 | 2798474.48 |
| 2017 | all quarters | 44379 | 7090569.24 |
| 2018 | Q1 | 20980 | 3234063.16 |
| 2018 | Q2 | 19897 | 3322317.25 |
| 2018 | Q3 | 12655 | 2036923.55 |
| 2018 | all quarters | 53532 | 8593303.96 |

*First 12 of 13 rows.*

## 15_payment_mix

**How do customers pay?**

Concepts: aggregation, share of total · [query](../../sql/analysis/15_payment_mix.sql)

| payment_type | orders | paid | paid_share_pct | mean_installments |
|---|---|---|---|---|
| credit_card | 76505 | 12542084.19 | 78.3 | 3.5 |
| boleto | 19784 | 2869361.27 | 17.9 |  |
| voucher | 3866 | 379436.87 | 2.4 |  |
| debit_card | 1528 | 217989.79 | 1.4 |  |
| not_defined | 3 | 0.00 | 0.0 |  |

## 16_installments_and_order_value

**Do customers who split payments place larger orders?**

Concepts: CASE bucketing, median · [query](../../sql/analysis/16_installments_and_order_value.sql)

| installments | orders | median_paid | mean_paid |
|---|---|---|---|
| 1 | 47617 | 79.33 | 120.46 |
| 2-3 | 22549 | 111.76 | 135.68 |
| 4-6 | 16022 | 128.53 | 182.23 |
| 7-10 | 11682 | 206.53 | 334.04 |
| 11+ | 336 | 217.11 | 362.25 |

## 17_payment_reconciliation

**Do payments match what was ordered? (data quality and finance control)**

Concepts: CTE, absolute difference, conditional counts · [query](../../sql/analysis/17_payment_reconciliation.sql)

| orders_checked | matching | overpaid | underpaid | mismatch_pct | net_difference |
|---|---|---|---|---|---|
| 98665 | 98405 | 241 | 19 | 0.264 | 2870.39 |

## 18_delivery_time_by_state

**How long do customers wait, and where is it worst?**

Concepts: percentiles, HAVING · [query](../../sql/analysis/18_delivery_time_by_state.sql)

| customer_state | delivered_orders | median_days | p90_days | late_pct |
|---|---|---|---|---|
| AM | 145 | 25.9 | 39.1 | 2.8 |
| AL | 397 | 22.3 | 39.4 | 21.4 |
| PA | 946 | 21.1 | 39.2 | 11.2 |
| MA | 717 | 19.2 | 34.3 | 17.4 |
| PB | 517 | 18.2 | 34.9 | 10.4 |
| CE | 1279 | 18.2 | 34.7 | 13.8 |
| SE | 335 | 18.0 | 35.5 | 15.2 |
| RO | 243 | 17.6 | 29.5 | 2.9 |
| BA | 3256 | 16.9 | 31.8 | 12.2 |
| PI | 476 | 16.3 | 30.1 | 13.9 |
| MT | 886 | 16.1 | 27.8 | 6.0 |
| RN | 474 | 16.1 | 32.9 | 9.3 |

*First 12 of 24 rows.*

## 19_late_rate_by_month

**Is on-time delivery improving?**

Concepts: boolean to integer average, LAG difference · [query](../../sql/analysis/19_late_rate_by_month.sql)

| month | delivered_orders | late_pct | change_in_points |
|---|---|---|---|
| 2017-01-01 | 750 | 2.9 |  |
| 2017-02-01 | 1653 | 3.0 | 0.0 |
| 2017-03-01 | 2546 | 4.6 | 1.6 |
| 2017-04-01 | 2303 | 6.6 | 2.0 |
| 2017-05-01 | 3545 | 3.0 | -3.6 |
| 2017-06-01 | 3135 | 3.0 | 0.0 |
| 2017-07-01 | 3872 | 2.8 | -0.2 |
| 2017-08-01 | 4193 | 2.9 | 0.1 |
| 2017-09-01 | 4150 | 4.4 | 1.5 |
| 2017-10-01 | 4478 | 4.2 | -0.2 |
| 2017-11-01 | 7288 | 12.4 | 8.2 |
| 2017-12-01 | 5513 | 7.5 | -4.9 |

*First 12 of 20 rows.*

## 20_distance_and_delivery

**How much does seller-to-customer distance drive delivery time and lateness?**

Concepts: multi-table JOIN, haversine distance, bucketing · [query](../../sql/analysis/20_distance_and_delivery.sql)

| distance | orders | median_days | late_pct | mean_freight |
|---|---|---|---|---|
| 0-100 km | 17696 | 5.1 | 4.5 | 13.25 |
| 100-500 km | 36465 | 9.4 | 6.2 | 20.69 |
| 500-1000 km | 25390 | 12.2 | 7.2 | 23.79 |
| 1000-2000 km | 9608 | 15.4 | 9.6 | 32.69 |
| 2000+ km | 5571 | 18.3 | 12.1 | 39.53 |

## 21_order_funnel

**At which step do orders drop out between purchase and review?**

Concepts: funnel analysis, UNION ALL, FIRST_VALUE · [query](../../sql/analysis/21_order_funnel.sql)

| step | name | orders | pct_of_start | pct_of_previous |
|---|---|---|---|---|
| 1 | purchased | 99441 | 100.0 |  |
| 2 | approved | 99281 | 99.8 | 99.8 |
| 3 | shipped | 97658 | 98.2 | 98.4 |
| 4 | delivered | 96476 | 97.0 | 98.8 |
| 5 | reviewed | 95830 | 96.4 | 99.3 |

## 22_freight_by_weight

**How does product weight affect freight cost?**

Concepts: NTILE deciles · [query](../../sql/analysis/22_freight_by_weight.sql)

| weight_decile | min_weight_g | max_weight_g | mean_freight | freight_pct_of_price |
|---|---|---|---|---|
| 1 | 2 | 150 | 14.81 | 29.6 |
| 2 | 150 | 250 | 14.63 | 24.6 |
| 3 | 250 | 350 | 15.23 | 18.6 |
| 4 | 350 | 500 | 16.14 | 14.5 |
| 5 | 500 | 700 | 16.47 | 14.4 |
| 6 | 700 | 1000 | 17.57 | 15.6 |
| 7 | 1000 | 1500 | 18.25 | 17.0 |
| 8 | 1500 | 2450 | 19.84 | 15.5 |
| 9 | 2450 | 6200 | 24.48 | 13.1 |
| 10 | 6200 | 40425 | 42.50 | 16.7 |

## 23_reviews_by_delay

**How much does a late delivery hurt the review score?**

Concepts: CASE bucketing, conditional share · [query](../../sql/analysis/23_reviews_by_delay.sql)

| delivery | reviewed_orders | mean_score | one_star_pct | five_star_pct |
|---|---|---|---|---|
| a) 8+ days early | 70934 | 4.32 | 6.5 | 63.6 |
| b) 1-7 days early | 17234 | 4.20 | 7.1 | 57.5 |
| c) on the promised day | 1280 | 4.03 | 8.5 | 50.6 |
| d) 1-3 days late | 1852 | 3.29 | 25.1 | 33.2 |
| e) 4-7 days late | 1748 | 2.10 | 58.6 | 14.1 |
| f) 8+ days late | 2782 | 1.70 | 69.8 | 7.0 |

## 24_lowest_rated_categories

**Which categories disappoint customers even when delivery is on time?**

Concepts: DISTINCT pairs to avoid fan-out, HAVING · [query](../../sql/analysis/24_lowest_rated_categories.sql)

| category | on_time_orders | mean_score | unhappy_pct |
|---|---|---|---|
| office_furniture | 1145 | 3.76 | 18.5 |
| fixed_telephony | 200 | 4.06 | 14.0 |
| home_confort | 353 | 4.06 | 14.7 |
| home_construction | 452 | 4.08 | 14.8 |
| audio | 305 | 4.12 | 14.4 |
| bed_bath_table | 8509 | 4.14 | 12.2 |
| market_place | 261 | 4.16 | 10.7 |
| unknown | 1282 | 4.16 | 13.4 |
| telephony | 3782 | 4.17 | 11.0 |
| air_conditioning | 233 | 4.19 | 12.0 |
| furniture_living_room | 380 | 4.19 | 10.5 |
| furniture_decor | 5820 | 4.19 | 11.9 |

*First 12 of 15 rows.*

## 25_best_rated_sellers

**Who are the best sellers, without rewarding a single lucky review?**

Concepts: shrinkage (Bayesian average), CROSS JOIN with a scalar CTE · [query](../../sql/analysis/25_best_rated_sellers.sql)

| seller_id | reviews | raw_score | adjusted_score |
|---|---|---|---|
| d13e50eaa47b4cbe9eb81465865d8cfc | 67 | 4.82 | 4.594 |
| 48efc9d94a9834137efd9ea76b065a38 | 33 | 5.00 | 4.565 |
| d9bd94811c3338dceb4181f3dbc0c73e | 54 | 4.80 | 4.543 |
| 83e197e95a1bbabc8c75e883ed016c47 | 47 | 4.81 | 4.527 |
| d566c37fa119d5e66c4e9052e83ee4ea | 64 | 4.69 | 4.496 |
| 1bb2bdb95f4841f1bba2c0d2cd83d3c9 | 80 | 4.64 | 4.487 |
| ac3508719a1d8f5b7614b798f70af136 | 101 | 4.60 | 4.485 |
| 289cdb325fb7e7f891c38608bf9e0962 | 110 | 4.57 | 4.469 |
| 080199a181c46c657dc5aa235411be3b | 78 | 4.62 | 4.468 |
| 376a891762bbdecbc02b4b6adec3fdda | 57 | 4.67 | 4.467 |
| 02f5837340d7eb4f653d676c7256523a | 30 | 4.83 | 4.460 |
| 116ccb1a1604bc88e4d234a8c23f33de | 61 | 4.64 | 4.457 |

*First 12 of 20 rows.*

## 26_sellers_with_late_problem

**Which established sellers are late at least twice as often as the marketplace?**

Concepts: scalar subquery in HAVING · [query](../../sql/analysis/26_sellers_with_late_problem.sql)

| seller_id | delivered_orders | late_pct | mean_score |
|---|---|---|---|
| 54965bbe3e4f07ae045b90b0b8541f52 | 73 | 30.1 | 3.14 |
| beadbee30901a7f61d031b6b686095ad | 64 | 23.4 | 3.91 |
| a49928bcdf77c55c6d6e05e09a9b4ca5 | 96 | 21.9 | 3.03 |
| 712e6ed8aa4aa1fa65dab41fed5737e4 | 77 | 20.8 | 3.39 |
| 06a2c3af7b3aee5d69171b0e14f0ee87 | 389 | 19.0 | 4.01 |
| 002100f778ceb8431b7a1020ff7ab48f | 50 | 18.0 | 3.96 |
| ea566164622c6b439516ab18062c42cd | 50 | 18.0 | 3.78 |
| cac4c8e7b1ca6252d8f20b2fc1a2e4af | 74 | 17.6 | 3.56 |
| 6039e27294dc75811c0d8a39069f52c0 | 63 | 17.5 | 3.73 |
| 88460e8ebdecbfecb5f9601833981930 | 246 | 17.1 | 3.43 |
| 1ca7077d890b907f89be8c954a02686a | 108 | 16.7 | 2.39 |
| d20b021d3efdf267a402c402a48ea64b | 86 | 16.3 | 3.75 |

*First 12 of 30 rows.*

## 27_seller_concentration

**How dependent is the marketplace on its largest sellers?**

Concepts: NTILE, nested aggregation · [query](../../sql/analysis/27_seller_concentration.sql)

| decile | sellers | revenue | share_pct | cumulative_share_pct |
|---|---|---|---|---|
| 1 | 306 | 9108736.71 | 67.5 | 67.5 |
| 2 | 306 | 2039171.22 | 15.1 | 82.6 |
| 3 | 306 | 1032339.25 | 7.7 | 90.3 |
| 4 | 305 | 550417.04 | 4.1 | 94.3 |
| 5 | 305 | 327304.49 | 2.4 | 96.8 |
| 6 | 305 | 201878.28 | 1.5 | 98.3 |
| 7 | 305 | 117478.58 | 0.9 | 99.1 |
| 8 | 305 | 67215.86 | 0.5 | 99.6 |
| 9 | 305 | 36256.64 | 0.3 | 99.9 |
| 10 | 305 | 13602.67 | 0.1 | 100.0 |

## 28_new_sellers_per_month

**Is the seller base still growing?**

Concepts: first event per entity, running total · [query](../../sql/analysis/28_new_sellers_per_month.sql)

| month | new_sellers | sellers_to_date |
|---|---|---|
| 2016-09-01 | 3 | 3 |
| 2016-10-01 | 141 | 144 |
| 2016-12-01 | 1 | 145 |
| 2017-01-01 | 151 | 296 |
| 2017-02-01 | 228 | 524 |
| 2017-03-01 | 173 | 697 |
| 2017-04-01 | 116 | 813 |
| 2017-05-01 | 124 | 937 |
| 2017-06-01 | 76 | 1013 |
| 2017-07-01 | 115 | 1128 |
| 2017-08-01 | 129 | 1257 |
| 2017-09-01 | 127 | 1384 |

*First 12 of 23 rows.*

## 29_top_sellers_per_state

**Who leads each state?**

Concepts: DENSE_RANK, top-N per group · [query](../../sql/analysis/29_top_sellers_per_state.sql)

| state | state_rank | seller_id | revenue |
|---|---|---|---|
| AC | 1 | 4be2e7f96b4fd749d52dff41f80e39dd | 267.00 |
| AM | 1 | 327b89b872c14d1c0be7235ef4871685 | 1177.00 |
| BA | 1 | 53243585a1d6dc2643021fd1853d8905 | 222776.05 |
| BA | 2 | c72de06d72748d1a0dfb2125be43ba63 | 17522.00 |
| BA | 3 | 75d34ebb1bd0bd7dde40dd507b8169c3 | 14928.29 |
| CE | 1 | bbf9ad41dca6603e614efcdad7aab8c4 | 7846.00 |
| CE | 2 | dbdd0ec73a4817971d962698f2fea022 | 6384.00 |
| CE | 3 | 8d79c8a04e42d722a75097ce5cbcf2ef | 2777.72 |
| DF | 1 | 44073f8b7e41514de3b7815dd0237f4f | 18729.64 |
| DF | 2 | f3b80352b986ab4d1057a4b724be19d0 | 10505.10 |
| DF | 3 | 3c487ae8f8d7542beff5788e2e0aea83 | 9385.70 |
| ES | 1 | 001cca7ae9ae17fb1caed9dfb1094831 | 25080.03 |

*First 12 of 57 rows.*

## 30_longest_selling_streaks

**Which sellers have sold in the most consecutive months?**

Concepts: gaps and islands · [query](../../sql/analysis/30_longest_selling_streaks.sql)

| seller_id | streak_start | streak_end | months |
|---|---|---|---|
| 1554a68530182680ad5c8b042c3ab563 | 2017-01-01 | 2018-08-01 | 20 |
| 16090f2ca825584b5a147ab24aa30c86 | 2017-01-01 | 2018-08-01 | 20 |
| 2138ccb85b11a4ec1e37afbd1c8eda1f | 2017-01-01 | 2018-08-01 | 20 |
| 218d46b86c1881d022bce9c68a7d4b15 | 2017-01-01 | 2018-08-01 | 20 |
| 41b39e28db005d9731d9d485a83b4c38 | 2017-01-01 | 2018-08-01 | 20 |
| 440dd6ab244315c632130ecfb63827b1 | 2017-01-01 | 2018-08-01 | 20 |
| 46dc3b2cc0980fb8ec44634e21d2718e | 2017-01-01 | 2018-08-01 | 20 |
| 4a3ca9315b744ce9f8e9374361493884 | 2017-01-01 | 2018-08-01 | 20 |
| 4e922959ae960d389249c378d1c939f5 | 2017-01-01 | 2018-08-01 | 20 |
| 54a1852d1b8f10312c55e906355666ee | 2017-01-01 | 2018-08-01 | 20 |
| 5a8e7d5003a1f221f9e1d6e411de7c23 | 2017-01-01 | 2018-08-01 | 20 |
| 620c87c171fb2a6dd6e8bb4dec959fc6 | 2017-01-01 | 2018-08-01 | 20 |

*First 12 of 20 rows.*

## 31_repeat_purchase_rate

**How many marketplace customers ever come back?**

Concepts: histogram of a count · [query](../../sql/analysis/31_repeat_purchase_rate.sql)

| order_count | customers | share_pct |
|---|---|---|
| 1 | 93099 | 96.88 |
| 2 | 2745 | 2.86 |
| 3 | 203 | 0.21 |
| 4 | 30 | 0.03 |
| 5 | 8 | 0.01 |
| 6 | 6 | 0.01 |
| 7 | 3 | 0.00 |
| 9 | 1 | 0.00 |
| 17 | 1 | 0.00 |

## 32_days_to_second_order

**When customers do return, how long does it take?**

Concepts: LEAD, ROW_NUMBER, percentiles, FILTER · [query](../../sql/analysis/32_days_to_second_order.sql)

| customers | returned_on_another_day | returned_pct | p25_days | median_days | p75_days |
|---|---|---|---|---|---|
| 96096 | 2149 | 2.24 | 22.0 | 72.0 | 175.0 |

## 33_return_rate_by_first_delivery

**Are customers less likely to return after a late first delivery?**

Concepts: DISTINCT ON, equal observation window · [query](../../sql/analysis/33_return_rate_by_first_delivery.sql)

| first_delivery | customers | returned_within_180_days | return_pct |
|---|---|---|---|
| late | 3866 | 98 | 2.53 |
| on time | 52306 | 1510 | 2.89 |

## 34_top_customers

**Who are the most valuable marketplace customers?**

Concepts: JOIN, aggregation, LIMIT · [query](../../sql/analysis/34_top_customers.sql)

| customer_unique_id | state | orders | total_spent | mean_score |
|---|---|---|---|---|
| 0a0a92112bd4c708ca5fde585afaa872 | RJ | 1 | 13664.08 | 1.0 |
| da122df9eeddfedc1dc1f5349a1a690c | RJ | 2 | 7571.63 | 5.0 |
| 763c8b1c9c68a0229c42c9fc6f662b93 | ES | 1 | 7274.88 | 1.0 |
| dc4802a71eae9be1dd28f5d788ceb526 | MS | 1 | 6929.31 | 5.0 |
| 459bef486812aa25204be022145caa62 | ES | 1 | 6922.21 |  |
| ff4159b92c40ebe40454e3e6a7c35ed6 | SP | 1 | 6726.66 | 5.0 |
| 4007669dec559734d6f53e029e360987 | MG | 1 | 6081.54 | 1.0 |
| eebb5dda148d3893cdaf5b5ca3040ccb | SP | 1 | 4764.34 | 4.0 |
| 48e1ac109decbb87765a3eade6854098 | PB | 1 | 4681.78 | 5.0 |
| c8460e4251689ba205045f3ea17884a1 | RS | 4 | 4655.88 | 4.0 |
| edde2314c6c30e864a128ac95d6b2112 | SP | 1 | 4513.32 | 5.0 |
| a229eba70ec1c2abef51f04987deb7a5 | RJ | 1 | 4445.50 | 5.0 |

*First 12 of 20 rows.*

## 35_categories_bought_together

**When a basket mixes categories, which pairs appear more often than chance?**

Concepts: self join, support and lift, choosing the right baseline · [query](../../sql/analysis/35_categories_bought_together.sql)

| category_a | category_b | orders_together | pct_of_mixed_baskets | lift |
|---|---|---|---|---|
| health_beauty | perfumery | 12 | 1.7 | 4.79 |
| bed_bath_table | home_confort | 43 | 5.9 | 3.16 |
| baby | toys | 19 | 2.6 | 2.97 |
| baby | cool_stuff | 20 | 2.8 | 2.37 |
| construction_tools_lights | furniture_decor | 11 | 1.5 | 2.19 |
| health_beauty | sports_leisure | 14 | 1.9 | 2.17 |
| furniture_decor | home_construction | 13 | 1.8 | 1.79 |
| bed_bath_table | furniture_decor | 70 | 9.6 | 1.27 |
| housewares | sports_leisure | 11 | 1.5 | 1.17 |
| garden_tools | housewares | 11 | 1.5 | 1.07 |
| furniture_decor | housewares | 24 | 3.3 | 0.84 |
| furniture_decor | garden_tools | 17 | 2.3 | 0.83 |

*First 12 of 17 rows.*

## 36_cohort_retention

**Of the customers who first bought in a given month, how many buy again N months later?**

Concepts: cohort analysis, DISTINCT activity, month arithmetic · [query](../../sql/analysis/36_cohort_retention.sql)

| cohort_month | cohort_size | month_number | active_customers | retention_pct |
|---|---|---|---|---|
| 2009-12-01 | 951 | 0 | 951 | 100.0 |
| 2009-12-01 | 951 | 1 | 331 | 34.8 |
| 2009-12-01 | 951 | 2 | 317 | 33.3 |
| 2009-12-01 | 951 | 3 | 404 | 42.5 |
| 2009-12-01 | 951 | 4 | 359 | 37.7 |
| 2009-12-01 | 951 | 5 | 342 | 36.0 |
| 2009-12-01 | 951 | 6 | 358 | 37.6 |
| 2009-12-01 | 951 | 7 | 327 | 34.4 |
| 2009-12-01 | 951 | 8 | 321 | 33.8 |
| 2009-12-01 | 951 | 9 | 344 | 36.2 |
| 2009-12-01 | 951 | 10 | 401 | 42.2 |
| 2009-12-01 | 951 | 11 | 471 | 49.5 |

*First 12 of 300 rows.*

## 37_cohort_revenue

**How much has each cohort spent per acquired customer after 3, 6 and 12 months?**

Concepts: conditional aggregation over a time window, NULL for unfinished windows · [query](../../sql/analysis/37_cohort_revenue.sql)

| cohort_month | customers | spend_3m | spend_6m | spend_12m |
|---|---|---|---|---|
| 2009-12-01 | 951 | 1455 | 2462 | 4898 |
| 2010-01-01 | 366 | 723 | 1210 | 2105 |
| 2010-02-01 | 374 | 734 | 1079 | 1710 |
| 2010-03-01 | 440 | 737 | 1100 | 1784 |
| 2010-04-01 | 294 | 589 | 864 | 1237 |
| 2010-05-01 | 253 | 573 | 820 | 1079 |
| 2010-06-01 | 267 | 640 | 1054 | 1593 |
| 2010-07-01 | 187 | 585 | 863 | 1199 |
| 2010-08-01 | 162 | 642 | 839 | 1137 |
| 2010-09-01 | 235 | 948 | 1183 | 1998 |
| 2010-10-01 | 369 | 623 | 764 | 1080 |
| 2010-11-01 | 328 | 609 | 702 | 1005 |

*First 12 of 21 rows.*

## 38_rfm_scores

**How do customers score on recency, frequency and monetary value?**

Concepts: NTILE scoring, chained CTEs · [query](../../sql/analysis/38_rfm_scores.sql)

| customer_id | recency_days | frequency | monetary | r_score | f_score | m_score |
|---|---|---|---|---|---|---|
| 18102 | 1 | 145 | 579128.64 | 5 | 5 | 5 |
| 14646 | 2 | 143 | 523375.74 | 5 | 5 | 5 |
| 14156 | 10 | 144 | 298470.30 | 5 | 5 | 5 |
| 14911 | 2 | 371 | 259994.73 | 5 | 5 | 5 |
| 17450 | 9 | 49 | 233835.91 | 5 | 5 | 5 |
| 13694 | 4 | 142 | 191279.15 | 5 | 5 | 5 |
| 17511 | 3 | 60 | 169710.87 | 5 | 5 | 5 |
| 12415 | 25 | 23 | 143275.72 | 4 | 5 | 5 |
| 16684 | 5 | 53 | 141955.55 | 5 | 5 | 5 |
| 15061 | 4 | 126 | 125720.73 | 5 | 5 | 5 |
| 15311 | 1 | 207 | 113262.39 | 5 | 5 | 5 |
| 13089 | 3 | 200 | 111210.62 | 5 | 5 | 5 |

*First 12 of 50 rows.*

## 39_rfm_segments

**Which customer groups exist, and where does the money come from?**

Concepts: CASE segmentation on window results · [query](../../sql/analysis/39_rfm_segments.sql)

| segment | customers | customer_share_pct | revenue_share_pct | mean_recency_days | mean_orders | mean_spent |
|---|---|---|---|---|---|---|
| Champions | 1463 | 25.1 | 69.9 | 20 | 15.5 | 7906 |
| Loyal | 1216 | 20.8 | 14.6 | 78 | 5.4 | 1986 |
| At risk | 824 | 14.1 | 8.7 | 370 | 5.0 | 1741 |
| Lost | 1512 | 25.9 | 3.9 | 456 | 1.3 | 432 |
| Needs attention | 379 | 6.5 | 1.5 | 106 | 1.4 | 637 |
| New or promising | 445 | 7.6 | 1.5 | 29 | 1.5 | 547 |

## 40_days_between_orders

**After how many quiet days should we worry about a customer?**

Concepts: LAG over dates, percentiles; this distribution justifies the churn window · [query](../../sql/analysis/40_days_between_orders.sql)

| gaps | p25_p50_p75_p80_p90_p95 | within_90_days_pct |
|---|---|---|
| 26933 | [13.0, 32.0, 71.0, 88.0, 148.0, 221.0] | 80.6 |

## 41_customer_value_deciles

**How concentrated is revenue among customers?**

Concepts: NTILE, cumulative share · [query](../../sql/analysis/41_customer_value_deciles.sql)

| decile | customers | min_spent | max_spent | revenue_share_pct | cumulative_pct |
|---|---|---|---|---|---|
| 1 | 584 | 5346 | 579129 | 63.0 | 63.0 |
| 2 | 584 | 2868 | 5333 | 13.6 | 76.6 |
| 3 | 584 | 1792 | 2868 | 8.0 | 84.6 |
| 4 | 584 | 1199 | 1792 | 5.2 | 89.8 |
| 5 | 584 | 855 | 1199 | 3.6 | 93.4 |
| 6 | 584 | 600 | 855 | 2.6 | 95.9 |
| 7 | 584 | 402 | 600 | 1.7 | 97.7 |
| 8 | 584 | 282 | 402 | 1.2 | 98.9 |
| 9 | 584 | 161 | 282 | 0.8 | 99.6 |
| 10 | 583 | 3 | 161 | 0.4 | 100.0 |

## 42_monthly_customer_status

**Each month, how many customers are new, retained, won back or gone quiet?**

Concepts: LAG and LEAD over active months, status logic · [query](../../sql/analysis/42_monthly_customer_status.sql)

| month | active | new | retained | won_back | quiet_next_month |
|---|---|---|---|---|---|
| 2009-12-01 | 951 | 951 | 0 | 0 | 620.0 |
| 2010-01-01 | 697 | 366 | 331 | 0 | 439.0 |
| 2010-02-01 | 768 | 374 | 258 | 136 | 458.0 |
| 2010-03-01 | 1048 | 440 | 310 | 298 | 673.0 |
| 2010-04-01 | 937 | 294 | 375 | 268 | 596.0 |
| 2010-05-01 | 962 | 253 | 341 | 368 | 596.0 |
| 2010-06-01 | 1034 | 267 | 366 | 401 | 644.0 |
| 2010-07-01 | 922 | 187 | 390 | 345 | 572.0 |
| 2010-08-01 | 909 | 162 | 350 | 397 | 547.0 |
| 2010-09-01 | 1131 | 235 | 362 | 534 | 671.0 |
| 2010-10-01 | 1486 | 369 | 460 | 657 | 834.0 |
| 2010-11-01 | 1602 | 328 | 652 | 622 | 1079.0 |

*First 12 of 24 rows.*

## 43_new_vs_returning_revenue

**How much monthly revenue comes from first orders and how much from returning customers?**

Concepts: ROW_NUMBER to find the first order, conditional sums · [query](../../sql/analysis/43_new_vs_returning_revenue.sql)

| month | first_order_revenue | returning_revenue | returning_share_pct |
|---|---|---|---|
| 2009-12-01 | 393398 | 277014 | 41.3 |
| 2010-01-01 | 142923 | 385021 | 72.9 |
| 2010-02-01 | 146572 | 342761 | 70.0 |
| 2010-03-01 | 175655 | 484106 | 73.4 |
| 2010-04-01 | 116664 | 452591 | 79.5 |
| 2010-05-01 | 100567 | 474264 | 82.5 |
| 2010-06-01 | 114538 | 505788 | 81.5 |
| 2010-07-01 | 61732 | 506752 | 89.1 |
| 2010-08-01 | 55214 | 522133 | 90.4 |
| 2010-09-01 | 143661 | 648615 | 81.9 |
| 2010-10-01 | 152359 | 834775 | 84.6 |
| 2010-11-01 | 139040 | 992003 | 87.7 |

*First 12 of 25 rows.*

## 44_products_bought_together

**Which products should be recommended together?**

Concepts: self join, support, confidence, lift, aggregating before joining labels · [query](../../sql/analysis/44_products_bought_together.sql)

| product_a | product_b | orders_together | confidence_a_to_b_pct | lift |
|---|---|---|---|---|
| COFFEE MUG DOG + BALL DESIGN | COFFEE MUG CAT + BIRD DESIGN | 390 | 74.7 | 46.2 |
| POPPY'S PLAYHOUSE BEDROOM | POPPY'S PLAYHOUSE LIVINGROOM | 459 | 65.5 | 45.8 |
| STRAWBERRY BATH SPONGE | APPLE BATH SPONGE | 302 | 58.9 | 45.6 |
| POPPY'S PLAYHOUSE LIVINGROOM | POPPY'S PLAYHOUSE KITCHEN | 473 | 84.2 | 44.8 |
| POPPY'S PLAYHOUSE BEDROOM | POPPY'S PLAYHOUSE KITCHEN | 554 | 79.0 | 42.1 |
| WOODEN STAR CHRISTMAS SCANDINAVIAN | WOODEN TREE CHRISTMAS SCANDINAVIAN | 436 | 56.8 | 40.5 |
| SMALL DOLLY MIX DESIGN ORANGE BOWL | SMALL MARSHMALLOWS PINK BOWL | 456 | 62.3 | 40.0 |
| SET/10 PINK POLKADOT PARTY CANDLES | SET/10 BLUE SPOTTY PARTY CANDLES | 486 | 60.4 | 37.9 |
| CHARLIE+LOLA PINK HOT WATER BOTTLE | CHARLIE + LOLA RED HOT WATER BOTTLE | 374 | 56.6 | 37.2 |
| KEY FOB , GARAGE DESIGN | KEY FOB , BACK DOOR | 402 | 64.6 | 37.0 |
| BALLOONS  WRITING SET | DINOSAURS  WRITING SET | 329 | 51.2 | 36.3 |
| SCANDINAVIAN PAISLEY PICNIC BAG | PINK VINTAGE PAISLEY PICNIC BAG | 368 | 56.8 | 35.9 |

*First 12 of 25 rows.*

## 45_product_cancellation_rate

**Which products are cancelled most often?**

Concepts: conditional aggregation, HAVING · [query](../../sql/analysis/45_product_cancellation_rate.sql)

| stock_code | description | sale_lines | cancelled_lines | cancelled_per_100_sales |
|---|---|---|---|---|
| 79323W | WHITE CHERRY LIGHTS | 350 | 126 | 36.0 |
| 75049L | LARGE CIRCULAR MIRROR MOBILE | 356 | 55 | 15.4 |
| 37449 | CERAMIC CAKE STAND + HANGING CAKES | 481 | 71 | 14.8 |
| 21527 | RED RETROSPOT TRADITIONAL TEAPOT | 854 | 114 | 13.3 |
| 22061 | LARGE CAKE STAND  HANGING STRAWBERY | 525 | 64 | 12.2 |
| 22236 | CAKE STAND 3 TIER MAGIC GARDEN | 422 | 47 | 11.1 |
| 22138 | BAKING SET 9 PIECE RETROSPOT | 1939 | 209 | 10.8 |
| 23169 | CLASSIC GLASS COOKIE JAR | 317 | 34 | 10.7 |
| 35400 | WOODEN BOX ADVENT CALENDAR | 428 | 45 | 10.5 |
| 22634 | CHILDS BREAKFAST SET SPACEBOY | 510 | 53 | 10.4 |
| 21843 | RED RETROSPOT CAKE STAND | 1533 | 155 | 10.1 |
| 22168 | ORGANISER WOOD ANTIQUE WHITE | 314 | 31 | 9.9 |

*First 12 of 20 rows.*

## 46_revenue_by_country

**How dependent are we on the home market?**

Concepts: aggregation, RANK, share of total · [query](../../sql/analysis/46_revenue_by_country.sql)

| position | country | customers | orders | revenue | share_pct | mean_order_value |
|---|---|---|---|---|---|---|
| 1 | United Kingdom | 5326 | 36035 | 16349744 | 85.5 | 454 |
| 2 | EIRE | 3 | 579 | 606611 | 3.2 | 1048 |
| 3 | Netherlands | 22 | 214 | 546279 | 2.9 | 2553 |
| 4 | Germany | 107 | 753 | 380540 | 2.0 | 505 |
| 5 | France | 93 | 598 | 296262 | 1.5 | 495 |
| 6 | Australia | 15 | 86 | 166837 | 0.9 | 1940 |
| 7 | Switzerland | 22 | 84 | 93351 | 0.5 | 1111 |
| 8 | Spain | 38 | 141 | 85144 | 0.4 | 604 |
| 9 | Sweden | 19 | 99 | 84558 | 0.4 | 854 |
| 10 | Denmark | 12 | 42 | 63478 | 0.3 | 1511 |
| 11 | Belgium | 29 | 143 | 56823 | 0.3 | 397 |
| 12 | Portugal | 22 | 84 | 46932 | 0.2 | 559 |

*First 12 of 15 rows.*

## 47_top_products_per_country

**What sells best in each of the five largest export markets?**

Concepts: LATERAL join as a top-N-per-group technique · [query](../../sql/analysis/47_top_products_per_country.sql)

| country | position | description | revenue |
|---|---|---|---|
| EIRE | 1 | REGENCY CAKESTAND 3 TIER | 14612 |
| EIRE | 2 | SET/5 RED RETROSPOT LID GLASS BOWLS | 7728 |
| EIRE | 3 | RED RETROSPOT CAKE STAND | 6272 |
| Netherlands | 1 | ROUND SNACK BOXES SET OF4 WOODLAND | 13315 |
| Netherlands | 2 | WHITE HANGING HEART T-LIGHT HOLDER | 10933 |
| Netherlands | 3 | DOLLY GIRL LUNCH BOX | 10798 |
| Germany | 1 | REGENCY CAKESTAND 3 TIER | 13421 |
| Germany | 2 | ROUND SNACK BOXES SET OF4 WOODLAND | 7726 |
| Germany | 3 | ROUND SNACK BOXES SET OF 4 FRUITS | 4574 |
| France | 1 | RABBIT NIGHT LIGHT | 7277 |
| France | 2 | RED TOADSTOOL LED NIGHT LIGHT | 4407 |
| France | 3 | ROUND SNACK BOXES SET OF4 WOODLAND | 3643 |

*First 12 of 15 rows.*

## 48_rolling_active_customers

**How many customers bought in the 90 days before each month end?**

Concepts: generate_series, range join, distinct count over a sliding period · [query](../../sql/analysis/48_rolling_active_customers.sql)

| month_end | active_90d | orders_per_active_customer |
|---|---|---|
| 2010-03-01 | 1691 | 2.08 |
| 2010-04-01 | 1779 | 1.99 |
| 2010-05-01 | 1950 | 2.02 |
| 2010-06-01 | 2012 | 2.02 |
| 2010-07-01 | 2013 | 2.02 |
| 2010-08-01 | 1992 | 2.08 |
| 2010-09-01 | 1925 | 2.09 |
| 2010-10-01 | 2018 | 2.05 |
| 2010-11-01 | 2474 | 1.99 |
| 2010-12-01 | 2856 | 2.19 |
| 2011-01-01 | 2639 | 2.27 |
| 2011-02-01 | 2176 | 2.20 |

*First 12 of 22 rows.*
