-- question: Are customers less likely to return after a late first delivery?
-- concepts: DISTINCT ON, equal observation window
-- note: everyone gets the same 180 days to come back; later first orders are left out.
WITH first_orders AS (
    SELECT DISTINCT ON (customer_unique_id)
        customer_unique_id, order_id, purchased_at, is_late
    FROM marketplace.fact_orders
    ORDER BY customer_unique_id, purchased_at, order_id
)
SELECT
    CASE WHEN f.is_late THEN 'late' ELSE 'on time' END AS first_delivery,
    count(*) AS customers,
    count(*) FILTER (WHERE again.found) AS returned_within_180_days,
    round(100.0 * count(*) FILTER (WHERE again.found) / count(*), 2) AS return_pct
FROM first_orders AS f
CROSS JOIN LATERAL (
    SELECT EXISTS (
        SELECT 1
        FROM marketplace.fact_orders AS o
        WHERE o.customer_unique_id = f.customer_unique_id
          AND o.order_id <> f.order_id
          AND o.purchased_at >  f.purchased_at
          AND o.purchased_at <= f.purchased_at + INTERVAL '180 days'
    ) AS found
) AS again
WHERE f.is_late IS NOT NULL
  AND f.purchased_at <= TIMESTAMP '2018-08-31' - INTERVAL '180 days'
GROUP BY 1
ORDER BY 1;
