-- question: Which three categories lead each month?
-- concepts: RANK with PARTITION BY, top-N per group
WITH monthly AS (
    SELECT date_trunc('month', i.purchase_date)::date AS month, p.category, sum(i.price) AS revenue
    FROM marketplace.fact_order_items AS i
    JOIN marketplace.dim_products AS p USING (product_id)
    WHERE i.order_status NOT IN ('canceled', 'unavailable')
      AND i.purchase_date >= DATE '2017-01-01' AND i.purchase_date < DATE '2018-09-01'
    GROUP BY 1, 2
),
ranked AS (
    SELECT *, rank() OVER (PARTITION BY month ORDER BY revenue DESC) AS revenue_rank
    FROM monthly
)
SELECT month, revenue_rank, category, revenue
FROM ranked
WHERE revenue_rank <= 3
ORDER BY month, revenue_rank;
