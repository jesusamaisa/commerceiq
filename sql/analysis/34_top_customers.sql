-- question: Who are the most valuable marketplace customers?
-- concepts: JOIN, aggregation, LIMIT
SELECT
    o.customer_unique_id,
    c.state,
    count(*) AS orders,
    sum(o.item_value + o.freight_value) AS total_spent,
    round(avg(o.review_score), 1) AS mean_score
FROM marketplace.fact_orders AS o
JOIN marketplace.dim_customers AS c USING (customer_unique_id)
WHERE o.is_valid_sale
GROUP BY o.customer_unique_id, c.state
ORDER BY total_spent DESC
LIMIT 20;
