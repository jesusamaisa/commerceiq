-- question: How much do we sell each month?
-- concepts: GROUP BY, FILTER
SELECT
    date_trunc('month', purchase_date)::date            AS month,
    count(*)                                            AS orders,
    count(*) FILTER (WHERE order_status = 'delivered')  AS delivered_orders,
    sum(item_value + freight_value)                     AS revenue
FROM marketplace.fact_orders
WHERE is_valid_sale
GROUP BY 1
ORDER BY 1;
