-- question: Do payments match what was ordered? (data quality and finance control)
-- concepts: CTE, absolute difference, conditional counts
WITH differences AS (
    SELECT order_id, payment_value - (item_value + freight_value) AS difference
    FROM marketplace.fact_orders
    WHERE item_count > 0 AND payment_value IS NOT NULL
)
SELECT
    count(*)                                            AS orders_checked,
    count(*) FILTER (WHERE abs(difference) <= 0.05)     AS matching,
    count(*) FILTER (WHERE difference > 0.05)           AS overpaid,
    count(*) FILTER (WHERE difference < -0.05)          AS underpaid,
    round(100.0 * count(*) FILTER (WHERE abs(difference) > 0.05) / count(*), 3) AS mismatch_pct,
    sum(difference)                                     AS net_difference
FROM differences;
