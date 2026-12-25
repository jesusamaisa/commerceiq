-- question: At which step do orders drop out between purchase and review?
-- concepts: funnel analysis, UNION ALL, FIRST_VALUE
WITH steps AS (
    SELECT
        count(*)                                                     AS purchased,
        count(o.approved_at)                                         AS approved,
        count(o.shipped_at)                                          AS shipped,
        count(o.delivered_at)                                        AS delivered,
        count(r.order_id) FILTER (WHERE o.delivered_at IS NOT NULL)  AS reviewed
    FROM staging.stg_orders AS o
    LEFT JOIN marketplace.fact_reviews AS r USING (order_id)
),
long AS (
    SELECT 1 AS step, 'purchased' AS name, purchased AS orders FROM steps
    UNION ALL SELECT 2, 'approved', approved FROM steps
    UNION ALL SELECT 3, 'shipped', shipped FROM steps
    UNION ALL SELECT 4, 'delivered', delivered FROM steps
    UNION ALL SELECT 5, 'reviewed', reviewed FROM steps
)
SELECT
    step,
    name,
    orders,
    round(100.0 * orders / first_value(orders) OVER (ORDER BY step), 1) AS pct_of_start,
    round(100.0 * orders / lag(orders) OVER (ORDER BY step), 1)         AS pct_of_previous
FROM long
ORDER BY step;
