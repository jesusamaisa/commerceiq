-- question: How do customers score on recency, frequency and monetary value?
-- concepts: NTILE scoring, chained CTEs
WITH reference AS (SELECT max(ordered_at)::date + 1 AS as_of FROM retail.fact_orders),
base AS (
    SELECT
        c.customer_id,
        r.as_of - c.last_order_at::date AS recency_days,
        c.order_count                   AS frequency,
        c.total_spent                   AS monetary
    FROM retail.dim_customers AS c CROSS JOIN reference AS r
)
SELECT
    customer_id,
    recency_days,
    frequency,
    monetary,
    ntile(5) OVER (ORDER BY recency_days DESC, customer_id) AS r_score,
    ntile(5) OVER (ORDER BY frequency, customer_id)         AS f_score,
    ntile(5) OVER (ORDER BY monetary, customer_id)          AS m_score
FROM base
ORDER BY monetary DESC
LIMIT 50;
