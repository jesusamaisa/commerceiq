-- question: How much does seller-to-customer distance drive delivery time and lateness?
-- concepts: multi-table JOIN, haversine distance, bucketing
-- note: single-seller orders only, otherwise one order has several distances.
WITH shipments AS (
    SELECT DISTINCT ON (o.order_id)
        o.order_id,
        o.delivery_days,
        o.is_late,
        o.freight_value,
        2 * 6371 * asin(sqrt(
            power(sin(radians(c.latitude - s.latitude) / 2), 2)
            + cos(radians(s.latitude)) * cos(radians(c.latitude))
              * power(sin(radians(c.longitude - s.longitude) / 2), 2)
        )) AS distance_km
    FROM marketplace.fact_orders AS o
    JOIN marketplace.fact_order_items AS i USING (order_id)
    JOIN marketplace.dim_sellers AS se USING (seller_id)
    JOIN marketplace.dim_location AS s ON s.zip_prefix = se.zip_prefix
    JOIN marketplace.dim_location AS c ON c.zip_prefix = o.customer_zip_prefix
    WHERE o.delivered_at IS NOT NULL AND o.seller_count = 1
    ORDER BY o.order_id
)
SELECT
    CASE
        WHEN distance_km < 100 THEN '0-100 km'
        WHEN distance_km < 500 THEN '100-500 km'
        WHEN distance_km < 1000 THEN '500-1000 km'
        WHEN distance_km < 2000 THEN '1000-2000 km'
        ELSE '2000+ km'
    END AS distance,
    count(*) AS orders,
    round(percentile_cont(0.5) WITHIN GROUP (ORDER BY delivery_days)::numeric, 1) AS median_days,
    round(100.0 * avg(is_late::int), 1) AS late_pct,
    round(avg(freight_value), 2) AS mean_freight
FROM shipments
GROUP BY 1
ORDER BY min(distance_km);
