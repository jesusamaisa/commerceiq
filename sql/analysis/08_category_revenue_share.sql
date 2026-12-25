-- question: How much of revenue does each category contribute?
-- concepts: window over an aggregate
SELECT
    p.category,
    sum(i.price)                                              AS revenue,
    round(100 * sum(i.price) / sum(sum(i.price)) OVER (), 2)  AS revenue_share_pct,
    round(avg(i.price), 2)                                    AS mean_price
FROM marketplace.fact_order_items AS i
JOIN marketplace.dim_products AS p USING (product_id)
WHERE i.order_status NOT IN ('canceled', 'unavailable')
GROUP BY p.category
ORDER BY revenue DESC;
