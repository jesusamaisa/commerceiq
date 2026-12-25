-- question: How concentrated is revenue among customers?
-- concepts: NTILE, cumulative share
WITH deciles AS (
    SELECT total_spent, ntile(10) OVER (ORDER BY total_spent DESC) AS decile FROM retail.dim_customers
)
SELECT
    decile,
    count(*) AS customers,
    round(min(total_spent), 0) AS min_spent,
    round(max(total_spent), 0) AS max_spent,
    round(100 * sum(total_spent) / sum(sum(total_spent)) OVER (), 1) AS revenue_share_pct,
    round(100 * sum(sum(total_spent)) OVER (ORDER BY decile) / sum(sum(total_spent)) OVER (), 1) AS cumulative_pct
FROM deciles
GROUP BY decile
ORDER BY decile;
