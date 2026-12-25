# Building the Power BI report

The warehouse is ready for Power BI, but the report itself is not part of this repository yet.
Power BI Desktop is a Windows application and the report has to be built there. The measures below
follow the warehouse columns but have not been run in Power BI.

1. *Get data → PostgreSQL database*. Server `127.0.0.1:5433`, database `commerceiq`, mode *Import*.
2. Select the `marketplace` tables, and `retail.fact_orders` and `retail.dim_customers`.
3. Create these relationships (one to many, single direction):

| From | To |
|---|---|
| `dim_date[date_day]` | `fact_orders[purchase_date]` |
| `dim_customers[customer_unique_id]` | `fact_orders[customer_unique_id]` |
| `fact_orders[order_id]` | `fact_order_items[order_id]` |
| `dim_products[product_id]` | `fact_order_items[product_id]` |
| `dim_sellers[seller_id]` | `fact_order_items[seller_id]` |

4. Mark `dim_date` as the date table and add the measures:

```dax
Revenue = CALCULATE(SUMX(fact_orders, fact_orders[item_value] + fact_orders[freight_value]), fact_orders[is_valid_sale] = TRUE())
Orders = CALCULATE(COUNTROWS(fact_orders), fact_orders[is_valid_sale] = TRUE())
Average Order Value = DIVIDE([Revenue], [Orders])
Revenue Last Month = CALCULATE([Revenue], DATEADD(dim_date[date_day], -1, MONTH))
Revenue Growth % = DIVIDE([Revenue] - [Revenue Last Month], [Revenue Last Month])
Late Delivery % = DIVIDE(CALCULATE(COUNTROWS(fact_orders), fact_orders[is_late] = TRUE()), CALCULATE(COUNTROWS(fact_orders), NOT ISBLANK(fact_orders[delivered_at])))
Mean Review Score = AVERAGE(fact_orders[review_score])
```

5. Check the totals against SQL before designing anything: `sql/analysis/14_revenue_subtotals.sql`
   gives 98,207 orders and 15,735,527.03 in revenue over all years.

| Page | Content | Compare with |
|---|---|---|
| Overview | Revenue, orders, growth, average order value | analyses 01–06, 14 |
| Products | Category share, Pareto, monthly leaders | 07–11 |
| Delivery | Late rate by month and state, review score by delay | 18–23 |
| Customers | Cohorts, RFM segments, value deciles | 36–43 |
| Churn and forecast | `reports/campaign_curves.csv`, `reports/forecast.csv` | `reports/*.json` |
