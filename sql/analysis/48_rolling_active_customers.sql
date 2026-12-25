-- question: How many customers bought in the 90 days before each month end?
-- concepts: generate_series, range join, distinct count over a sliding period
SELECT
    month_end::date AS month_end,
    count(DISTINCT o.customer_id) AS active_90d,
    round(count(*)::numeric / count(DISTINCT o.customer_id), 2) AS orders_per_active_customer
FROM generate_series(DATE '2010-03-01', DATE '2011-12-01', INTERVAL '1 month') AS month_end
JOIN retail.fact_orders AS o
    ON o.ordered_at >= month_end - INTERVAL '90 days' AND o.ordered_at < month_end
WHERE o.customer_id IS NOT NULL
GROUP BY month_end
ORDER BY month_end;
