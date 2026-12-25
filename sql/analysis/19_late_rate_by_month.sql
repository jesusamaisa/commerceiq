-- question: Is on-time delivery improving?
-- concepts: boolean to integer average, LAG difference
WITH monthly AS (
    SELECT
        date_trunc('month', purchase_date)::date AS month,
        count(*)                                 AS delivered_orders,
        100.0 * avg(is_late::int)                AS late_pct
    FROM marketplace.fact_orders
    WHERE delivered_at IS NOT NULL
      AND purchase_date >= DATE '2017-01-01' AND purchase_date < DATE '2018-09-01'
    GROUP BY 1
)
SELECT
    month,
    delivered_orders,
    round(late_pct, 1) AS late_pct,
    round(late_pct - lag(late_pct) OVER (ORDER BY month), 1) AS change_in_points
FROM monthly
ORDER BY month;
