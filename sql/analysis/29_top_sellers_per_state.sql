-- question: Who leads each state?
-- concepts: DENSE_RANK, top-N per group
WITH seller_revenue AS (
    SELECT s.state, i.seller_id, sum(i.price) AS revenue
    FROM marketplace.fact_order_items AS i
    JOIN marketplace.dim_sellers AS s USING (seller_id)
    WHERE i.order_status NOT IN ('canceled', 'unavailable')
    GROUP BY s.state, i.seller_id
),
ranked AS (
    SELECT *, dense_rank() OVER (PARTITION BY state ORDER BY revenue DESC) AS state_rank
    FROM seller_revenue
)
SELECT state, state_rank, seller_id, revenue
FROM ranked
WHERE state_rank <= 3
ORDER BY state, state_rank;
