-- question: When customers do return, how long does it take?
-- concepts: LEAD, ROW_NUMBER, percentiles, FILTER
-- note: a quarter of "second orders" are placed on the same day as the first (one cart split in
-- note: two), so only orders on a later day count as a return.
WITH days AS (
    SELECT DISTINCT customer_unique_id, purchase_date FROM marketplace.fact_orders
),
sequenced AS (
    SELECT
        lead(purchase_date) OVER w - purchase_date AS days_to_next,
        row_number() OVER w                        AS visit_number
    FROM days
    WINDOW w AS (PARTITION BY customer_unique_id ORDER BY purchase_date)
)
SELECT
    count(*)            AS customers,
    count(days_to_next) AS returned_on_another_day,
    round(100.0 * count(days_to_next) / count(*), 2) AS returned_pct,
    percentile_cont(0.25) WITHIN GROUP (ORDER BY days_to_next) AS p25_days,
    percentile_cont(0.50) WITHIN GROUP (ORDER BY days_to_next) AS median_days,
    percentile_cont(0.75) WITHIN GROUP (ORDER BY days_to_next) AS p75_days
FROM sequenced
WHERE visit_number = 1;
