-- question: Is the average order value representative, or pulled up by a few large baskets?
-- concepts: ordered-set aggregates (percentile_cont)
SELECT
    date_trunc('quarter', purchase_date)::date AS quarter,
    count(*)                                   AS orders,
    round(avg(item_value + freight_value), 2)  AS mean_order_value,
    round(percentile_cont(0.5) WITHIN GROUP (ORDER BY item_value + freight_value)::numeric, 2) AS median_order_value,
    round(percentile_cont(0.9) WITHIN GROUP (ORDER BY item_value + freight_value)::numeric, 2) AS p90_order_value
FROM marketplace.fact_orders
WHERE is_valid_sale AND item_count > 0
GROUP BY 1
ORDER BY 1;
