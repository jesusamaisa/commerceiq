-- question: Which products bring in the most revenue?
-- concepts: JOIN, ORDER BY, LIMIT
SELECT
    i.product_id,
    p.category,
    count(*)     AS units_sold,
    sum(i.price) AS revenue
FROM marketplace.fact_order_items AS i
JOIN marketplace.dim_products AS p USING (product_id)
WHERE i.order_status NOT IN ('canceled', 'unavailable')
GROUP BY i.product_id, p.category
ORDER BY revenue DESC
LIMIT 20;
