-- question: Revenue by year and quarter, with subtotals, in one pass?
-- concepts: ROLLUP, GROUPING
SELECT
    CASE WHEN grouping(d.year) = 1 THEN 'all years' ELSE d.year::text END       AS year,
    CASE WHEN grouping(d.quarter) = 1 THEN 'all quarters' ELSE 'Q' || d.quarter END AS quarter,
    count(*)                          AS orders,
    sum(o.item_value + o.freight_value) AS revenue
FROM marketplace.fact_orders AS o
JOIN marketplace.dim_date AS d ON d.date_day = o.purchase_date
WHERE o.is_valid_sale
GROUP BY ROLLUP (d.year, d.quarter)
ORDER BY grouping(d.year), d.year, grouping(d.quarter), d.quarter;
