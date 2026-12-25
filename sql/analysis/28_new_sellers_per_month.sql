-- question: Is the seller base still growing?
-- concepts: first event per entity, running total
WITH first_sale AS (
    SELECT seller_id, date_trunc('month', min(purchased_at))::date AS month
    FROM marketplace.fact_order_items
    GROUP BY seller_id
)
SELECT month, count(*) AS new_sellers, sum(count(*)) OVER (ORDER BY month) AS sellers_to_date
FROM first_sale
GROUP BY month
ORDER BY month;
