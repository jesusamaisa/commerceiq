-- question: When do customers buy? (staffing and campaign timing)
-- concepts: EXTRACT, percentage of total with a window over an aggregate
SELECT
    extract(isodow FROM purchased_at)::int AS iso_weekday,
    extract(hour FROM purchased_at)::int   AS hour,
    count(*)                               AS orders,
    round(100.0 * count(*) / sum(count(*)) OVER (), 2) AS share_pct
FROM marketplace.fact_orders
WHERE is_valid_sale
GROUP BY 1, 2
ORDER BY 1, 2;
