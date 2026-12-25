-- question: Do customers who split payments place larger orders?
-- concepts: CASE bucketing, median
SELECT
    CASE
        WHEN max_installments <= 1 THEN '1'
        WHEN max_installments <= 3 THEN '2-3'
        WHEN max_installments <= 6 THEN '4-6'
        WHEN max_installments <= 10 THEN '7-10'
        ELSE '11+'
    END AS installments,
    count(*) AS orders,
    round(percentile_cont(0.5) WITHIN GROUP (ORDER BY payment_value)::numeric, 2) AS median_paid,
    round(avg(payment_value), 2) AS mean_paid
FROM marketplace.fact_orders
WHERE is_valid_sale AND max_installments IS NOT NULL
GROUP BY 1
ORDER BY min(max_installments);
