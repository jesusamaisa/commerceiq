-- question: Where are our customers, and how much does freight add to their bill?
-- concepts: GROUP BY, ratio of sums
SELECT
    customer_state,
    count(*)                                                AS orders,
    count(DISTINCT customer_unique_id)                      AS customers,
    sum(item_value)                                         AS item_revenue,
    round(100 * sum(freight_value) / nullif(sum(item_value), 0), 1) AS freight_pct_of_items
FROM marketplace.fact_orders
WHERE is_valid_sale
GROUP BY customer_state
ORDER BY item_revenue DESC;
