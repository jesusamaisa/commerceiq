-- question: What sells best in each of the five largest export markets?
-- concepts: LATERAL join as a top-N-per-group technique
WITH markets AS (
    SELECT country, sum(order_value) AS revenue
    FROM retail.fact_orders
    WHERE country <> 'United Kingdom'
    GROUP BY country
    ORDER BY revenue DESC
    LIMIT 5
)
SELECT m.country, best.position, best.description, best.revenue
FROM markets AS m
CROSS JOIN LATERAL (
    SELECT
        row_number() OVER (ORDER BY sum(l.line_value) DESC) AS position,
        p.description,
        round(sum(l.line_value), 0) AS revenue
    FROM retail.fact_lines AS l
    JOIN retail.dim_products AS p USING (stock_code)
    WHERE l.country = m.country AND l.line_type = 'sale' AND NOT l.is_reversed
    GROUP BY l.stock_code, p.description
    ORDER BY revenue DESC
    LIMIT 3
) AS best
ORDER BY m.revenue DESC, best.position;
