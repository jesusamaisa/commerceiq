-- question: Which established sellers are late at least twice as often as the marketplace?
-- concepts: scalar subquery in HAVING
SELECT
    i.seller_id,
    count(*) AS delivered_orders,
    round(100.0 * avg(o.is_late::int), 1) AS late_pct,
    round(avg(o.review_score), 2) AS mean_score
FROM (SELECT DISTINCT order_id, seller_id FROM marketplace.fact_order_items) AS i
JOIN marketplace.fact_orders AS o USING (order_id)
WHERE o.delivered_at IS NOT NULL
GROUP BY i.seller_id
HAVING count(*) >= 50
   AND avg(o.is_late::int) >= 2 * (
       SELECT avg(is_late::int) FROM marketplace.fact_orders WHERE delivered_at IS NOT NULL
   )
ORDER BY late_pct DESC;
