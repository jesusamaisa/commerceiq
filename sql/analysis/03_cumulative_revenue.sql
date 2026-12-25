-- question: How does revenue build up within each year?
-- concepts: running total, PARTITION BY
WITH monthly AS (
    SELECT date_trunc('month', purchase_date)::date AS month,
           sum(item_value + freight_value)          AS revenue
    FROM marketplace.fact_orders
    WHERE is_valid_sale
    GROUP BY 1
)
SELECT
    month,
    revenue,
    sum(revenue) OVER (
        PARTITION BY extract(year FROM month)
        ORDER BY month
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS revenue_year_to_date
FROM monthly
ORDER BY month;
