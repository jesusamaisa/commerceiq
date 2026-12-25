-- question: How do customers pay?
-- concepts: aggregation, share of total
SELECT
    payment_type,
    count(DISTINCT order_id)                                             AS orders,
    sum(payment_value)                                                   AS paid,
    round(100 * sum(payment_value) / sum(sum(payment_value)) OVER (), 1) AS paid_share_pct,
    round(avg(payment_installments) FILTER (WHERE payment_type = 'credit_card'), 1) AS mean_installments
FROM marketplace.fact_payments
GROUP BY payment_type
ORDER BY paid DESC;
