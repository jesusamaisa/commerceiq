-- question: How dependent are we on the home market?
-- concepts: aggregation, RANK, share of total
SELECT
    rank() OVER (ORDER BY sum(order_value) DESC) AS position,
    country,
    count(DISTINCT customer_id) AS customers,
    count(*) AS orders,
    round(sum(order_value), 0) AS revenue,
    round(100 * sum(order_value) / sum(sum(order_value)) OVER (), 1) AS share_pct,
    round(avg(order_value), 0) AS mean_order_value
FROM retail.fact_orders
GROUP BY country
ORDER BY position
LIMIT 15;
