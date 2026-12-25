-- Customer features and churn label as of one cutoff date.
-- Everything in `known` was visible before the cutoff: a sale cancelled after the cutoff still
-- counts as a sale here, because nobody knew about the cancellation yet.
-- Population: customers with an order in the 180 days before the cutoff.
-- Label: 1 if the customer places no order in the 90 days from the cutoff.
WITH known AS (
    SELECT customer_id, invoice, invoice_day, stock_code, quantity, line_value, country
    FROM retail.fact_lines
    WHERE line_type = 'sale'
      AND customer_id IS NOT NULL
      AND invoiced_at < CAST(:cutoff AS date)
      AND (reversed_at IS NULL OR reversed_at >= CAST(:cutoff AS date))
),
-- Orders on the same day are one visit; split invoices would otherwise look like loyalty.
visits AS (
    SELECT
        customer_id,
        invoice_day,
        sum(line_value) AS visit_value,
        invoice_day - lag(invoice_day) OVER (PARTITION BY customer_id ORDER BY invoice_day) AS gap_days
    FROM known
    GROUP BY customer_id, invoice_day
),
visit_features AS (
    SELECT
        customer_id,
        CAST(:cutoff AS date) - max(invoice_day) AS recency_days,
        CAST(:cutoff AS date) - min(invoice_day) AS tenure_days,
        count(*)                                 AS visits_total,
        count(*) FILTER (WHERE invoice_day >= CAST(:cutoff AS date) - 90)  AS visits_90d,
        count(*) FILTER (WHERE invoice_day >= CAST(:cutoff AS date) - 180) AS visits_180d,
        sum(visit_value)                         AS spend_total,
        coalesce(sum(visit_value) FILTER (WHERE invoice_day >= CAST(:cutoff AS date) - 90), 0)  AS spend_90d,
        coalesce(sum(visit_value) FILTER (WHERE invoice_day >= CAST(:cutoff AS date) - 180), 0) AS spend_180d,
        avg(visit_value)                         AS mean_visit_value,
        avg(gap_days)                            AS mean_gap_days,
        stddev_samp(gap_days)                    AS sd_gap_days,
        count(DISTINCT date_trunc('month', invoice_day)) AS active_months
    FROM visits
    GROUP BY customer_id
),
product_features AS (
    SELECT
        customer_id,
        count(DISTINCT stock_code)                    AS distinct_products,
        count(*)::numeric / count(DISTINCT invoice)   AS lines_per_order,
        (max(country) = 'United Kingdom')::int        AS is_uk
    FROM known
    GROUP BY customer_id
),
cancellations AS (
    SELECT customer_id, count(DISTINCT invoice) AS cancellations_total
    FROM retail.fact_lines
    WHERE line_type = 'cancellation' AND invoiced_at < CAST(:cutoff AS date)
    GROUP BY customer_id
),
future AS (
    SELECT customer_id, count(*) AS future_orders, sum(order_value) AS future_spend
    FROM retail.fact_orders
    WHERE ordered_at >= CAST(:cutoff AS date)
      AND ordered_at < CAST(:cutoff AS date) + 90
    GROUP BY customer_id
)
SELECT
    CAST(:cutoff AS date) AS cutoff,
    v.*,
    p.distinct_products,
    p.lines_per_order,
    p.is_uk,
    coalesce(c.cancellations_total, 0) AS cancellations_total,
    (f.customer_id IS NULL)::int       AS churned,
    coalesce(f.future_spend, 0)        AS future_spend
FROM visit_features AS v
JOIN product_features AS p USING (customer_id)
LEFT JOIN cancellations AS c USING (customer_id)
LEFT JOIN future AS f USING (customer_id)
WHERE v.recency_days <= 180
ORDER BY v.customer_id;
