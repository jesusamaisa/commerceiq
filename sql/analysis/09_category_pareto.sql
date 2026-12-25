-- question: How few categories make up 80% of revenue?
-- concepts: chained CTEs, cumulative share
WITH category_revenue AS (
    SELECT p.category, sum(i.price) AS revenue
    FROM marketplace.fact_order_items AS i
    JOIN marketplace.dim_products AS p USING (product_id)
    WHERE i.order_status NOT IN ('canceled', 'unavailable')
    GROUP BY p.category
),
ranked AS (
    SELECT
        category,
        revenue,
        row_number() OVER (ORDER BY revenue DESC)                          AS position,
        sum(revenue) OVER (ORDER BY revenue DESC, category) / sum(revenue) OVER () AS cumulative_share
    FROM category_revenue
)
SELECT position, category, revenue, round(100 * cumulative_share, 1) AS cumulative_share_pct
FROM ranked
-- Keep the category that crosses the line as well.
WHERE cumulative_share - revenue / (SELECT sum(revenue) FROM category_revenue) < 0.80
ORDER BY position;
