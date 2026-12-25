"""How much does a late delivery cost in review score, and do late customers stay away?"""

import json

import numpy as np
import statsmodels.formula.api as smf

from commerceiq.config import get_settings
from commerceiq.db import read_sql
from commerceiq.experiments import two_proportion_test

QUERY = """
WITH main_item AS (
    -- The most expensive line stands for the order's category.
    SELECT DISTINCT ON (i.order_id) i.order_id, p.category
    FROM marketplace.fact_order_items AS i
    JOIN marketplace.dim_products AS p USING (product_id)
    ORDER BY i.order_id, i.price DESC, i.order_item_id
)
SELECT
    o.review_score, o.is_late::int AS is_late, o.delay_days, o.delivery_days::float AS delivery_days,
    o.item_value::float AS item_value, o.freight_value::float AS freight_value, o.item_count,
    o.customer_state AS state, m.category, to_char(o.purchased_at, 'YYYY-MM') AS month
FROM marketplace.fact_orders AS o
JOIN main_item AS m USING (order_id)
WHERE o.delivered_at IS NOT NULL AND o.review_score IS NOT NULL
"""


def run() -> dict:
    """Estimate the late-delivery effect with and without controls, and save the report."""
    settings = get_settings()
    frame = read_sql(QUERY)
    frame["log_item_value"] = np.log1p(frame["item_value"])
    frame["log_freight"] = np.log1p(frame["freight_value"])
    counts = frame["category"].value_counts()
    frame["category"] = frame["category"].where(frame["category"].map(counts) >= 100, "other")

    raw = smf.ols("review_score ~ is_late", frame).fit(cov_type="HC1")
    adjusted = smf.ols(
        "review_score ~ is_late + log_item_value + log_freight + item_count"
        " + C(state) + C(category) + C(month)",
        frame,
    ).fit(cov_type="HC1")

    returns = read_sql(
        (settings.sql_dir / "analysis" / "33_return_rate_by_first_delivery.sql").read_text(
            encoding="utf-8"
        )
    ).set_index("first_delivery")
    comparison = two_proportion_test(
        int(returns.loc["on time", "returned_within_180_days"]),
        int(returns.loc["on time", "customers"]),
        int(returns.loc["late", "returned_within_180_days"]),
        int(returns.loc["late", "customers"]),
    )
    report = {
        "orders": len(frame),
        "late_orders": int(frame["is_late"].sum()),
        "score_effect_raw": effect(raw),
        "score_effect_adjusted": effect(adjusted),
        "return_rate_difference": vars(comparison),
    }
    (settings.report_dir / "delivery_metrics.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8", newline="\n"
    )
    return report


def effect(fit) -> dict[str, float]:
    """Return the late-delivery coefficient with its 95% interval."""
    low, high = fit.conf_int().loc["is_late"]
    return {"estimate": float(fit.params["is_late"]), "ci_low": float(low), "ci_high": float(high)}
