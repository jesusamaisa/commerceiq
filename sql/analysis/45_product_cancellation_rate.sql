-- question: Which products are cancelled most often?
-- concepts: conditional aggregation, HAVING
SELECT
    l.stock_code,
    p.description,
    count(*) FILTER (WHERE l.line_type = 'sale')         AS sale_lines,
    count(*) FILTER (WHERE l.line_type = 'cancellation') AS cancelled_lines,
    round(100.0 * count(*) FILTER (WHERE l.line_type = 'cancellation')
          / count(*) FILTER (WHERE l.line_type = 'sale'), 1) AS cancelled_per_100_sales
FROM retail.fact_lines AS l
JOIN retail.dim_products AS p USING (stock_code)
GROUP BY l.stock_code, p.description
HAVING count(*) FILTER (WHERE l.line_type = 'sale') >= 300
ORDER BY cancelled_per_100_sales DESC
LIMIT 20;
