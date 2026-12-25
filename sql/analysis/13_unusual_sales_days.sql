-- question: Which days sold far more than the four weeks before them?
-- concepts: window frame that excludes the current row, subquery in FROM
SELECT date_day, orders, round(baseline, 1) AS baseline_orders, round(orders / baseline, 2) AS lift
FROM (
    SELECT
        d.date_day,
        count(o.order_id) AS orders,
        avg(count(o.order_id)) OVER (ORDER BY d.date_day ROWS BETWEEN 28 PRECEDING AND 1 PRECEDING) AS baseline
    FROM marketplace.dim_date AS d
    LEFT JOIN marketplace.fact_orders AS o ON o.purchase_date = d.date_day AND o.is_valid_sale
    WHERE d.date_day BETWEEN DATE '2017-01-01' AND DATE '2018-08-31'
    GROUP BY d.date_day
) AS daily
WHERE date_day >= DATE '2017-03-01' AND orders > 1.8 * baseline
ORDER BY lift DESC;
