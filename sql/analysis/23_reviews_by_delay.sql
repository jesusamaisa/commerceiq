-- question: How much does a late delivery hurt the review score?
-- concepts: CASE bucketing, conditional share
SELECT
    CASE
        WHEN delay_days <= -8 THEN 'a) 8+ days early'
        WHEN delay_days <= -1 THEN 'b) 1-7 days early'
        WHEN delay_days = 0 THEN 'c) on the promised day'
        WHEN delay_days <= 3 THEN 'd) 1-3 days late'
        WHEN delay_days <= 7 THEN 'e) 4-7 days late'
        ELSE 'f) 8+ days late'
    END AS delivery,
    count(*) AS reviewed_orders,
    round(avg(review_score), 2) AS mean_score,
    round(100.0 * avg((review_score = 1)::int), 1) AS one_star_pct,
    round(100.0 * avg((review_score = 5)::int), 1) AS five_star_pct
FROM marketplace.fact_orders
WHERE delay_days IS NOT NULL AND review_score IS NOT NULL
GROUP BY 1
ORDER BY 1;
