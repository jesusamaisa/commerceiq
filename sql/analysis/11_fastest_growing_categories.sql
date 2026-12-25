-- question: Which categories grew most, comparing the same months of two years?
-- concepts: conditional aggregation, HAVING
-- note: January-August is compared with January-August, so seasonality does not distort growth.
SELECT
    p.category,
    sum(i.price) FILTER (WHERE extract(year FROM i.purchase_date) = 2017) AS revenue_2017,
    sum(i.price) FILTER (WHERE extract(year FROM i.purchase_date) = 2018) AS revenue_2018,
    round(
        sum(i.price) FILTER (WHERE extract(year FROM i.purchase_date) = 2018)
        / sum(i.price) FILTER (WHERE extract(year FROM i.purchase_date) = 2017), 2
    ) AS growth_multiple
FROM marketplace.fact_order_items AS i
JOIN marketplace.dim_products AS p USING (product_id)
WHERE i.order_status NOT IN ('canceled', 'unavailable')
  AND extract(month FROM i.purchase_date) <= 8
  AND extract(year FROM i.purchase_date) IN (2017, 2018)
GROUP BY p.category
HAVING sum(i.price) FILTER (WHERE extract(year FROM i.purchase_date) = 2017) >= 20000
ORDER BY growth_multiple DESC;
