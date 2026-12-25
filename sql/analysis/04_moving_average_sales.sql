-- question: What is the daily sales trend once weekly noise is removed?
-- concepts: date spine, LEFT JOIN, window frame
-- note: days without orders must count as zero, so the calendar table drives the query.
WITH daily AS (
    SELECT d.date_day, count(o.order_id) AS orders
    FROM marketplace.dim_date AS d
    LEFT JOIN marketplace.fact_orders AS o
        ON o.purchase_date = d.date_day AND o.is_valid_sale
    WHERE d.date_day BETWEEN DATE '2017-01-01' AND DATE '2018-08-31'
    GROUP BY d.date_day
)
SELECT
    date_day,
    orders,
    CASE WHEN count(*) OVER w = 28 THEN round(avg(orders) OVER w, 1) END AS orders_ma28
FROM daily
WINDOW w AS (ORDER BY date_day ROWS BETWEEN 27 PRECEDING AND CURRENT ROW)
ORDER BY date_day;
