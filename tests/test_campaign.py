import numpy as np
import pandas as pd
import pytest

from commerceiq.campaign import CampaignAssumptions, customer_profit, policy_curves

BASE = CampaignAssumptions(
    contact_cost=2, margin=0.3, discount=0.1, save_rate=0.2, redemption_rate=0.5
)


def test_profit_by_hand():
    # Churner: 0.2 * (0.3 - 0.1) * 1000 - 2 = 38. Loyal: -(0.5 * 0.1 * 1000) - 2 = -52.
    assert customer_profit(np.array([1, 0]), np.array([1000, 1000]), BASE) == pytest.approx(
        [38, -52]
    )


def test_policies_agree_when_everyone_is_contacted():
    rng = np.random.default_rng(0)
    frame = pd.DataFrame(
        {
            "churn_probability": rng.random(500),
            "churned": rng.integers(0, 2, 500),
            "spend_180d": rng.gamma(2, 200, 500),
        }
    )
    last = policy_curves(frame, BASE).iloc[-1]
    assert last["highest_risk"] == pytest.approx(last["random"])
    assert last["highest_expected_profit"] == pytest.approx(last["random"])
