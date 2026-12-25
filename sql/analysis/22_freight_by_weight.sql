-- question: How does product weight affect freight cost?
-- concepts: NTILE deciles
WITH items AS (
    SELECT i.freight_value, i.price, p.weight_g, ntile(10) OVER (ORDER BY p.weight_g) AS weight_decile
    FROM marketplace.fact_order_items AS i
    JOIN marketplace.dim_products AS p USING (product_id)
    WHERE p.weight_g > 0
)
SELECT
    weight_decile,
    min(weight_g) AS min_weight_g,
    max(weight_g) AS max_weight_g,
    round(avg(freight_value), 2) AS mean_freight,
    round(100 * sum(freight_value) / sum(price), 1) AS freight_pct_of_price
FROM items
GROUP BY weight_decile
ORDER BY weight_decile;
