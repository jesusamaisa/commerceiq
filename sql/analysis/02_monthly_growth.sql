-- question: How fast is revenue growing month over month?
-- concepts: CTE, LAG, NULLIF
-- note: only months with full coverage are used; the first and last months of the export are partial.
WITH monthly AS (
    SELECT date_trunc('month', purchase_date)::date AS month,
           sum(item_value + freight_value)          AS revenue
    FROM marketplace.fact_orders
    WHERE is_valid_sale
      AND purchase_date >= DATE '2017-01-01'
      AND purchase_date <  DATE '2018-09-01'
    GROUP BY 1
)
SELECT
    month,
    revenue,
    lag(revenue) OVER (ORDER BY month) AS previous_revenue,
    round(100 * (revenue / nullif(lag(revenue) OVER (ORDER BY month), 0) - 1), 1) AS growth_pct
FROM monthly
ORDER BY month;
