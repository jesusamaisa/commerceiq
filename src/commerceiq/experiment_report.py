"""A/B testing study on real spending data with simulated random assignment.

No experiment was ever run on these customers. Assignment and treatment effect are simulated,
while the spending behind them is real; that keeps the skew that makes such tests hard.
"""

import json

import numpy as np
import pandas as pd

from commerceiq.churn import SEED, TEST_CUTOFF, load_snapshot
from commerceiq.config import get_settings
from commerceiq.experiments import (
    cuped_adjust,
    false_positive_rate_with_peeking,
    sample_size_two_proportions,
    welch_test,
)

RUNS = 2000
TRUE_LIFT = 0.10


def simulate_power(
    outcome: np.ndarray, covariate: np.ndarray, lift: float, rng: np.random.Generator
) -> dict[str, float]:
    """Return how often each analysis finds a multiplicative `lift` under random assignment."""
    found = {"plain": 0, "cuped": 0}
    for _ in range(RUNS):
        treated = rng.random(len(outcome)) < 0.5
        observed = np.where(treated, outcome * (1 + lift), outcome)
        for name, values in (
            ("plain", observed),
            ("cuped", cuped_adjust(observed, covariate)),
        ):
            found[name] += welch_test(values[~treated], values[treated]).p_value < 0.05
    return {name: count / RUNS for name, count in found.items()}


def run() -> dict:
    """Run the study and save the report."""
    settings = get_settings()
    rng = np.random.default_rng(SEED)
    frame = load_snapshot(TEST_CUTOFF)
    # Cap at the 99th percentile: a handful of wholesalers would otherwise decide every test.
    outcome = frame["future_spend"].clip(upper=frame["future_spend"].quantile(0.99)).to_numpy()
    covariate = frame["spend_180d"].clip(upper=frame["spend_180d"].quantile(0.99)).to_numpy()
    correlation = float(np.corrcoef(outcome, covariate)[0, 1])

    scored = pd.read_pickle(settings.model_dir / "churn_test_scored.pkl")
    riskiest = scored.nlargest(len(scored) // 10, "churn_probability")
    baseline_return = 1 - float(riskiest["churned"].mean())

    report = {
        "customers": len(frame),
        "note": "Assignment and effect are simulated; spending is real.",
        "spend_correlation_before_after": correlation,
        "variance_removed_by_cuped": correlation**2,
        "true_lift": TRUE_LIFT,
        "power": simulate_power(outcome, covariate, TRUE_LIFT, rng),
        "false_positive_rate": simulate_power(outcome, covariate, 0.0, rng),
        "peeking_false_positive_rate": {
            looks: false_positive_rate_with_peeking(0.10, 20_000, looks, 20_000, rng)
            for looks in (1, 2, 5, 10, 20)
        },
        "retention_test_design": {
            "return_rate_without_offer": baseline_return,
            "customers_per_group_for_points": {
                points: sample_size_two_proportions(baseline_return, points / 100)
                for points in (3, 5, 7, 10)
            },
            "riskiest_10pct_available": len(riskiest),
        },
    }
    (settings.report_dir / "experiment_metrics.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8", newline="\n"
    )
    return report
