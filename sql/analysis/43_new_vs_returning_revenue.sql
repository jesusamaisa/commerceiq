-- question: How much monthly revenue comes from first orders and how much from returning customers?
-- concepts: ROW_NUMBER to find the first order, conditional sums
WITH numbered AS (
    SELECT
        date_trunc('month', ordered_at)::date AS month,
        order_value,
        row_number() OVER (PARTITION BY customer_id ORDER BY ordered_at, invoice) AS order_number
    FROM retail.fact_orders
    WHERE customer_id IS NOT NULL
)
SELECT
    month,
    round(sum(order_value) FILTER (WHERE order_number = 1), 0) AS first_order_revenue,
    round(sum(order_value) FILTER (WHERE order_number > 1), 0) AS returning_revenue,
    round(100 * sum(order_value) FILTER (WHERE order_number > 1) / sum(order_value), 1) AS returning_share_pct
FROM numbered
GROUP BY month
ORDER BY month;
