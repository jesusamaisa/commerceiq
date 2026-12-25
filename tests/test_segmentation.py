import numpy as np
import pandas as pd
import pytest

from commerceiq.segmentation import explained_variance, rfm_rule


def test_explained_variance_bounds():
    outcome = np.array([1.0, 1.0, 5.0, 5.0])
    assert explained_variance(np.array([0, 0, 1, 1]), outcome) == pytest.approx(1.0)
    assert explained_variance(np.array([0, 1, 0, 1]), outcome) == pytest.approx(0.0)


def test_rfm_rule_names_the_extremes():
    n = 100
    frame = pd.DataFrame({"recency_days": np.arange(n), "visits_total": np.arange(n)[::-1] + 1})
    segments = rfm_rule(frame)
    assert segments.iloc[0] == "Champions"
    assert segments.iloc[-1] == "Lost"
