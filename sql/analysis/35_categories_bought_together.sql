-- question: When a basket mixes categories, which pairs appear more often than chance?
-- concepts: self join, support and lift, choosing the right baseline
-- note: fewer than 1% of baskets hold two categories. Lift is therefore measured among mixed
-- note: baskets only; against all baskets every pair would look like it repels the other.
WITH baskets AS (
    SELECT DISTINCT i.order_id, p.category
    FROM marketplace.fact_order_items AS i
    JOIN marketplace.dim_products AS p USING (product_id)
    WHERE p.category <> 'unknown'
),
mixed AS (
    SELECT order_id, category
    FROM (SELECT *, count(*) OVER (PARTITION BY order_id) AS categories FROM baskets) AS b
    WHERE categories >= 2
),
category_counts AS (SELECT category, count(*) AS orders FROM mixed GROUP BY category),
total AS (SELECT count(DISTINCT order_id)::numeric AS orders FROM mixed)
SELECT
    a.category AS category_a,
    b.category AS category_b,
    count(*)   AS orders_together,
    round(100 * count(*) / t.orders, 1) AS pct_of_mixed_baskets,
    round(count(*) * t.orders / (ca.orders * cb.orders), 2) AS lift
FROM mixed AS a
JOIN mixed AS b ON a.order_id = b.order_id AND a.category < b.category
JOIN category_counts AS ca ON ca.category = a.category
JOIN category_counts AS cb ON cb.category = b.category
CROSS JOIN total AS t
GROUP BY a.category, b.category, ca.orders, cb.orders, t.orders
HAVING count(*) >= 10
ORDER BY lift DESC;
