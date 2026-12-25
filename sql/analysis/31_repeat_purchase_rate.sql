-- question: How many marketplace customers ever come back?
-- concepts: histogram of a count
SELECT
    order_count,
    count(*) AS customers,
    round(100.0 * count(*) / sum(count(*)) OVER (), 2) AS share_pct
FROM marketplace.dim_customers
GROUP BY order_count
ORDER BY order_count;
