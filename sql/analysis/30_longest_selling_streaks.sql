-- question: Which sellers have sold in the most consecutive months?
-- concepts: gaps and islands
WITH active_months AS (
    SELECT DISTINCT seller_id, date_trunc('month', purchased_at)::date AS month
    FROM marketplace.fact_order_items
),
islands AS (
    -- Consecutive months minus their row number give the same constant within one streak.
    SELECT
        seller_id,
        month,
        month - (row_number() OVER (PARTITION BY seller_id ORDER BY month) * INTERVAL '1 month') AS streak_key
    FROM active_months
)
SELECT seller_id, min(month) AS streak_start, max(month) AS streak_end, count(*) AS months
FROM islands
GROUP BY seller_id, streak_key
ORDER BY months DESC, seller_id
LIMIT 20;
