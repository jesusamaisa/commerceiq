-- question: Which customer groups exist, and where does the money come from?
-- concepts: CASE segmentation on window results
WITH reference AS (SELECT max(ordered_at)::date + 1 AS as_of FROM retail.fact_orders),
scored AS (
    SELECT
        c.customer_id,
        r.as_of - c.last_order_at::date AS recency_days,
        c.order_count,
        c.total_spent,
        ntile(5) OVER (ORDER BY c.last_order_at, c.customer_id) AS r_score,
        ntile(5) OVER (ORDER BY c.order_count, c.customer_id)   AS f_score
    FROM retail.dim_customers AS c CROSS JOIN reference AS r
),
segmented AS (
    SELECT *,
        CASE
            WHEN r_score >= 4 AND f_score >= 4 THEN 'Champions'
            WHEN r_score >= 3 AND f_score >= 3 THEN 'Loyal'
            WHEN r_score >= 4 THEN 'New or promising'
            WHEN f_score >= 3 THEN 'At risk'
            WHEN r_score = 3 THEN 'Needs attention'
            ELSE 'Lost'
        END AS segment
    FROM scored
)
SELECT
    segment,
    count(*) AS customers,
    round(100.0 * count(*) / sum(count(*)) OVER (), 1) AS customer_share_pct,
    round(100 * sum(total_spent) / sum(sum(total_spent)) OVER (), 1) AS revenue_share_pct,
    round(avg(recency_days), 0) AS mean_recency_days,
    round(avg(order_count), 1)  AS mean_orders,
    round(avg(total_spent), 0)  AS mean_spent
FROM segmented
GROUP BY segment
ORDER BY revenue_share_pct DESC;
