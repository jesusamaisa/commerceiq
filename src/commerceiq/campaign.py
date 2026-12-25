"""Turn churn scores into a decision: whom to contact, and is it worth the money?

The profit figures rest on assumptions (cost, margin, save rate) that a company would have to
replace with its own numbers and confirm with an A/B test. A high churn risk also does not mean
that a customer can be persuaded.
"""

import json
from dataclasses import asdict, dataclass

import numpy as np
import pandas as pd

from commerceiq.config import get_settings


@dataclass(frozen=True)
class CampaignAssumptions:
    """Economics of a retention offer, in pounds and shares."""

    contact_cost: float = 2.0
    margin: float = 0.30
    discount: float = 0.10
    save_rate: float = 0.10  # share of would-be churners who stay because of the offer
    redemption_rate: float = 0.50  # share of loyal customers who use the discount anyway


def quarterly_value(frame: pd.DataFrame) -> np.ndarray:
    """Return expected 90-day spend, using the average of the last 180 days."""
    return frame["spend_180d"].to_numpy() / 2


def customer_profit(
    churn: np.ndarray, value: np.ndarray, assumptions: CampaignAssumptions
) -> np.ndarray:
    """Return the profit of contacting each customer.

    `churn` may be a probability (planning) or the 0/1 outcome (evaluation).
    """
    a = assumptions
    gain = churn * a.save_rate * (a.margin - a.discount) * value
    giveaway = (1 - churn) * a.redemption_rate * a.discount * value
    return gain - giveaway - a.contact_cost


def policy_curves(
    scored: pd.DataFrame, assumptions: CampaignAssumptions, steps: int = 100
) -> pd.DataFrame:
    """Return realised profit by share of customers contacted, for three targeting policies."""
    value = quarterly_value(scored)
    probability = scored["churn_probability"].to_numpy()
    realised = customer_profit(scored["churned"].to_numpy(), value, assumptions)
    rankings = {
        "highest_risk": np.argsort(-probability, kind="stable"),
        "highest_expected_profit": np.argsort(
            -customer_profit(probability, value, assumptions), kind="stable"
        ),
    }
    shares = np.linspace(1 / steps, 1, steps)
    counts = np.maximum(1, (shares * len(scored)).astype(int))
    curves = pd.DataFrame({"share": shares, "customers": counts})
    for name, order in rankings.items():
        curves[name] = np.cumsum(realised[order])[counts - 1]
    curves["random"] = realised.mean() * counts
    return curves


def profit_uncertainty(
    scored: pd.DataFrame, assumptions: CampaignAssumptions, runs: int = 2000, seed: int = 42
) -> dict[str, float]:
    """Resample customers to see how much the realised profit depends on a few large ones."""
    value = quarterly_value(scored)
    planned = customer_profit(scored["churn_probability"].to_numpy(), value, assumptions)
    contacted = planned > 0
    realised = np.where(
        contacted, customer_profit(scored["churned"].to_numpy(), value, assumptions), 0.0
    )
    rng = np.random.default_rng(seed)
    totals = [realised[rng.integers(0, len(realised), len(realised))].sum() for _ in range(runs)]
    low, high = np.percentile(totals, [2.5, 97.5])
    return {
        "contacted": int(contacted.sum()),
        "planned_profit": float(planned[contacted].sum()),
        "realised_profit": float(realised.sum()),
        "ci_low": float(low),
        "ci_high": float(high),
        "largest_single_customer": float(realised.max()),
        "realised_without_largest_customer": float(realised.sum() - realised.max()),
    }


def run() -> dict:
    """Evaluate the campaign on the test cutoff and save the report."""
    settings = get_settings()
    scored = pd.read_pickle(settings.model_dir / "churn_test_scored.pkl")
    base = CampaignAssumptions()
    curves = policy_curves(scored, base)
    planned = customer_profit(scored["churn_probability"].to_numpy(), quarterly_value(scored), base)
    chosen = planned > 0
    realised = customer_profit(scored["churned"].to_numpy(), quarterly_value(scored), base)

    sensitivity = []
    for save_rate in (0.05, 0.10, 0.20, 0.30):
        for discount in (0.05, 0.10):
            scenario = CampaignAssumptions(save_rate=save_rate, discount=discount)
            curve = policy_curves(scored, scenario)
            best = curve.loc[curve["highest_expected_profit"].idxmax()]
            sensitivity.append(
                {
                    "save_rate": save_rate,
                    "discount": discount,
                    "profit_top_10pct_by_risk": float(curve["highest_risk"].iloc[9]),
                    "profit_top_10pct_by_expected_profit": float(
                        curve["highest_expected_profit"].iloc[9]
                    ),
                    "profit_contact_everyone": float(curve["random"].iloc[-1]),
                    "best_share": float(best["share"]),
                    "best_profit": float(best["highest_expected_profit"]),
                }
            )
    report = {
        "assumptions": asdict(base),
        "customers": len(scored),
        "contacted_when_expected_profit_positive": int(chosen.sum()),
        "planned_profit": float(planned[chosen].sum()),
        "realised_profit": float(realised[chosen].sum()),
        "top_10pct": {
            k: float(curves[k].iloc[9])
            for k in ("highest_risk", "highest_expected_profit", "random")
        },
        "contact_everyone": float(curves["random"].iloc[-1]),
        "sensitivity": sensitivity,
        "viable_scenario": {"save_rate": 0.20, "discount": 0.05}
        | profit_uncertainty(scored, CampaignAssumptions(save_rate=0.20, discount=0.05)),
    }
    (settings.report_dir / "campaign_metrics.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8", newline="\n"
    )
    curves.to_csv(settings.report_dir / "campaign_curves.csv", index=False, lineterminator="\n")
    return report
