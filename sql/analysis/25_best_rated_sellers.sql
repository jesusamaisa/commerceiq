-- question: Who are the best sellers, without rewarding a single lucky review?
-- concepts: shrinkage (Bayesian average), CROSS JOIN with a scalar CTE
WITH seller_scores AS (
    SELECT i.seller_id, count(*) AS reviews, avg(o.review_score) AS mean_score
    FROM (SELECT DISTINCT order_id, seller_id FROM marketplace.fact_order_items) AS i
    JOIN marketplace.fact_orders AS o USING (order_id)
    WHERE o.review_score IS NOT NULL
    GROUP BY i.seller_id
),
overall AS (
    SELECT avg(review_score) AS mean_score FROM marketplace.fact_orders WHERE review_score IS NOT NULL
)
SELECT
    s.seller_id,
    s.reviews,
    round(s.mean_score, 2) AS raw_score,
    -- Each seller starts with 30 imaginary reviews at the marketplace average.
    round((s.reviews * s.mean_score + 30 * g.mean_score) / (s.reviews + 30), 3) AS adjusted_score
FROM seller_scores AS s
CROSS JOIN overall AS g
ORDER BY adjusted_score DESC
LIMIT 20;
