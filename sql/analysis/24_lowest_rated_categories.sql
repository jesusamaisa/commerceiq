-- question: Which categories disappoint customers even when delivery is on time?
-- concepts: DISTINCT pairs to avoid fan-out, HAVING
WITH order_categories AS (
    SELECT DISTINCT i.order_id, p.category
    FROM marketplace.fact_order_items AS i
    JOIN marketplace.dim_products AS p USING (product_id)
)
SELECT
    oc.category,
    count(*) AS on_time_orders,
    round(avg(o.review_score), 2) AS mean_score,
    round(100.0 * avg((o.review_score <= 2)::int), 1) AS unhappy_pct
FROM order_categories AS oc
JOIN marketplace.fact_orders AS o USING (order_id)
WHERE NOT o.is_late AND o.review_score IS NOT NULL
GROUP BY oc.category
HAVING count(*) >= 200
ORDER BY mean_score
LIMIT 15;
