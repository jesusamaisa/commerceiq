-- question: Which products should be recommended together?
-- concepts: self join, support, confidence, lift, aggregating before joining labels
-- note: pairs are counted on integer keys and filtered first; names are joined to the few
-- note: survivors. Joining names first took about twice as long (see docs/query-optimization.md).
WITH lines AS (
    SELECT DISTINCT invoice, stock_code
    FROM retail.fact_lines
    WHERE line_type = 'sale' AND NOT is_reversed
),
popular AS (
    SELECT stock_code, row_number() OVER (ORDER BY stock_code)::int AS product_key, count(*) AS orders
    FROM lines
    GROUP BY stock_code
    HAVING count(*) >= 500
),
baskets AS (
    SELECT dense_rank() OVER (ORDER BY l.invoice)::int AS order_key, p.product_key
    FROM lines AS l
    JOIN popular AS p USING (stock_code)
),
pairs AS (
    SELECT a.product_key AS key_a, b.product_key AS key_b, count(*) AS orders_together
    FROM baskets AS a
    JOIN baskets AS b ON a.order_key = b.order_key AND a.product_key < b.product_key
    GROUP BY a.product_key, b.product_key
    HAVING count(*) >= 200
),
total AS (SELECT count(*)::numeric AS orders FROM retail.fact_orders)
SELECT
    da.description AS product_a,
    db.description AS product_b,
    pairs.orders_together,
    round(100.0 * pairs.orders_together / pa.orders, 1) AS confidence_a_to_b_pct,
    round(pairs.orders_together * t.orders / (pa.orders * pb.orders), 1) AS lift
FROM pairs
JOIN popular AS pa ON pa.product_key = pairs.key_a
JOIN popular AS pb ON pb.product_key = pairs.key_b
JOIN retail.dim_products AS da ON da.stock_code = pa.stock_code
JOIN retail.dim_products AS db ON db.stock_code = pb.stock_code
CROSS JOIN total AS t
ORDER BY lift DESC
LIMIT 25;
