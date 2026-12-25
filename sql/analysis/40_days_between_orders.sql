-- question: After how many quiet days should we worry about a customer?
-- concepts: LAG over dates, percentiles; this distribution justifies the churn window
WITH visits AS (SELECT DISTINCT customer_id, order_day FROM retail.fact_orders WHERE customer_id IS NOT NULL),
gaps AS (
    SELECT order_day - lag(order_day) OVER (PARTITION BY customer_id ORDER BY order_day) AS gap_days
    FROM visits
)
SELECT
    count(gap_days) AS gaps,
    percentile_cont(ARRAY[0.25, 0.5, 0.75, 0.8, 0.9, 0.95]) WITHIN GROUP (ORDER BY gap_days) AS p25_p50_p75_p80_p90_p95,
    round(100.0 * avg((gap_days <= 90)::int), 1) AS within_90_days_pct
FROM gaps
WHERE gap_days IS NOT NULL;
