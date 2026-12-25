-- question: Of the customers who first bought in a given month, how many buy again N months later?
-- concepts: cohort analysis, DISTINCT activity, month arithmetic
-- note: the data starts in December 2009, so the first cohort also holds older customers.
WITH activity AS (
    SELECT DISTINCT
        c.cohort_month,
        o.customer_id,
        (extract(year FROM o.ordered_at) - extract(year FROM c.cohort_month)) * 12
        + extract(month FROM o.ordered_at) - extract(month FROM c.cohort_month) AS month_number
    FROM retail.fact_orders AS o
    JOIN retail.dim_customers AS c USING (customer_id)
),
sizes AS (
    SELECT cohort_month, count(*) AS cohort_size FROM retail.dim_customers GROUP BY cohort_month
)
SELECT
    a.cohort_month,
    s.cohort_size,
    a.month_number::int AS month_number,
    count(*) AS active_customers,
    round(100.0 * count(*) / s.cohort_size, 1) AS retention_pct
FROM activity AS a
JOIN sizes AS s USING (cohort_month)
-- December 2011 stops on the 9th; a partial month would look like a drop.
WHERE a.cohort_month + a.month_number * INTERVAL '1 month' < DATE '2011-12-01'
GROUP BY a.cohort_month, s.cohort_size, a.month_number
ORDER BY a.cohort_month, a.month_number;
