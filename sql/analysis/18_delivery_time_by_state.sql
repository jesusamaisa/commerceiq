-- question: How long do customers wait, and where is it worst?
-- concepts: percentiles, HAVING
SELECT
    customer_state,
    count(*) AS delivered_orders,
    round(percentile_cont(0.5) WITHIN GROUP (ORDER BY delivery_days)::numeric, 1) AS median_days,
    round(percentile_cont(0.9) WITHIN GROUP (ORDER BY delivery_days)::numeric, 1) AS p90_days,
    round(100.0 * avg(is_late::int), 1) AS late_pct
FROM marketplace.fact_orders
WHERE delivered_at IS NOT NULL
GROUP BY customer_state
HAVING count(*) >= 100
ORDER BY median_days DESC;
