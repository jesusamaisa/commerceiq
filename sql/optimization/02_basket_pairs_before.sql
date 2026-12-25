-- question: Which products should be recommended together?
-- concepts: self join limited by a CTE, support, confidence, lift
WITH popular AS (
    SELECT stock_code, count(DISTINCT invoice) AS orders
    FROM retail.fact_lines
    WHERE line_type = 'sale' AND NOT is_reversed
    GROUP BY stock_code
    HAVING count(DISTINCT invoice) >= 500
),
baskets AS (
    SELECT DISTINCT l.invoice, l.stock_code
    FROM retail.fact_lines AS l
    JOIN popular USING (stock_code)
    WHERE l.line_type = 'sale' AND NOT l.is_reversed
),
total AS (SELECT count(*)::numeric AS orders FROM retail.fact_orders)
SELECT
    da.description AS product_a,
    db.description AS product_b,
    count(*) AS orders_together,
    round(100.0 * count(*) / pa.orders, 1) AS confidence_a_to_b_pct,
    round(count(*) * t.orders / (pa.orders * pb.orders), 1) AS lift
FROM baskets AS a
JOIN baskets AS b ON a.invoice = b.invoice AND a.stock_code < b.stock_code
JOIN popular AS pa ON pa.stock_code = a.stock_code
JOIN popular AS pb ON pb.stock_code = b.stock_code
JOIN retail.dim_products AS da ON da.stock_code = a.stock_code
JOIN retail.dim_products AS db ON db.stock_code = b.stock_code
CROSS JOIN total AS t
GROUP BY da.description, db.description, pa.orders, pb.orders, t.orders
HAVING count(*) >= 200
ORDER BY lift DESC
LIMIT 25;
