-- Purchase days per customer before a cutoff and in the holdout period after it.
-- As in churn_snapshot.sql, cancellations after the cutoff are unknown to the model.
WITH history AS (
    SELECT customer_id, invoice_day, sum(line_value) AS visit_value
    FROM retail.fact_lines
    WHERE line_type = 'sale'
      AND customer_id IS NOT NULL
      AND invoiced_at < CAST(:cutoff AS date)
      AND (reversed_at IS NULL OR reversed_at >= CAST(:cutoff AS date))
    GROUP BY customer_id, invoice_day
),
numbered AS (
    SELECT *, row_number() OVER (PARTITION BY customer_id ORDER BY invoice_day) AS visit_number
    FROM history
),
holdout AS (
    SELECT customer_id, count(DISTINCT order_day) AS visits, sum(order_value) AS spend
    FROM retail.fact_orders
    WHERE ordered_at >= CAST(:cutoff AS date) AND ordered_at < CAST(:holdout_end AS date)
    GROUP BY customer_id
)
SELECT
    n.customer_id,
    count(*) - 1                                          AS repeat_visits,
    (max(n.invoice_day) - min(n.invoice_day)) / 7.0       AS last_visit_age,
    (CAST(:cutoff AS date) - min(n.invoice_day)) / 7.0    AS age,
    avg(n.visit_value) FILTER (WHERE n.visit_number > 1)  AS mean_repeat_value,
    sum(n.visit_value)                                    AS past_spend,
    coalesce(max(h.visits), 0)                            AS holdout_visits,
    coalesce(max(h.spend), 0)                             AS holdout_spend
FROM numbered AS n
LEFT JOIN holdout AS h USING (customer_id)
GROUP BY n.customer_id
ORDER BY n.customer_id;
