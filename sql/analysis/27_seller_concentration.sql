-- question: How dependent is the marketplace on its largest sellers?
-- concepts: NTILE, nested aggregation
WITH seller_revenue AS (
    SELECT seller_id, sum(price) AS revenue
    FROM marketplace.fact_order_items
    WHERE order_status NOT IN ('canceled', 'unavailable')
    GROUP BY seller_id
),
deciles AS (
    SELECT *, ntile(10) OVER (ORDER BY revenue DESC) AS decile FROM seller_revenue
)
SELECT
    decile,
    count(*) AS sellers,
    sum(revenue) AS revenue,
    round(100 * sum(revenue) / sum(sum(revenue)) OVER (), 1) AS share_pct,
    round(100 * sum(sum(revenue)) OVER (ORDER BY decile) / sum(sum(revenue)) OVER (), 1) AS cumulative_share_pct
FROM deciles
GROUP BY decile
ORDER BY decile;
