-- question: How much has each cohort spent per acquired customer after 3, 6 and 12 months?
-- concepts: conditional aggregation over a time window, NULL for unfinished windows
SELECT
    c.cohort_month,
    count(DISTINCT c.customer_id) AS customers,
    round(sum(o.order_value) FILTER (WHERE o.ordered_at < c.first_order_at + INTERVAL '3 months')
          / count(DISTINCT c.customer_id), 0) AS spend_3m,
    CASE WHEN c.cohort_month <= DATE '2011-05-01' THEN
        round(sum(o.order_value) FILTER (WHERE o.ordered_at < c.first_order_at + INTERVAL '6 months')
              / count(DISTINCT c.customer_id), 0) END AS spend_6m,
    CASE WHEN c.cohort_month <= DATE '2010-11-01' THEN
        round(sum(o.order_value) FILTER (WHERE o.ordered_at < c.first_order_at + INTERVAL '12 months')
              / count(DISTINCT c.customer_id), 0) END AS spend_12m
FROM retail.dim_customers AS c
JOIN retail.fact_orders AS o USING (customer_id)
WHERE c.cohort_month <= DATE '2011-08-01'
GROUP BY c.cohort_month
ORDER BY c.cohort_month;
