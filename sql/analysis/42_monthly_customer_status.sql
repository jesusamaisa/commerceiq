-- question: Each month, how many customers are new, retained, won back or gone quiet?
-- concepts: LAG and LEAD over active months, status logic
WITH months AS (
    SELECT DISTINCT customer_id, date_trunc('month', ordered_at)::date AS month
    FROM retail.fact_orders
    WHERE customer_id IS NOT NULL AND ordered_at < DATE '2011-12-01'
),
sequenced AS (
    SELECT *, lag(month) OVER w AS previous_month, lead(month) OVER w AS next_month
    FROM months
    WINDOW w AS (PARTITION BY customer_id ORDER BY month)
)
SELECT
    month,
    count(*) AS active,
    count(*) FILTER (WHERE previous_month IS NULL) AS new,
    count(*) FILTER (WHERE previous_month = month - INTERVAL '1 month') AS retained,
    count(*) FILTER (WHERE previous_month < month - INTERVAL '1 month') AS won_back,
    -- The last month has no following month to look at.
    CASE WHEN month < DATE '2011-11-01' THEN
        count(*) FILTER (WHERE next_month IS NULL OR next_month > month + INTERVAL '1 month')
    END AS quiet_next_month
FROM sequenced
GROUP BY month
ORDER BY month;
