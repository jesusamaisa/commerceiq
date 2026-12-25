from datetime import date, timedelta

import numpy as np
import pytest

from commerceiq.churn import (
    HORIZON_DAYS,
    TEST_CUTOFF,
    VALIDATION_CUTOFFS,
    apply_shift,
    lift_at,
    seasonal_shift,
    training_cutoffs,
)


@pytest.mark.parametrize("evaluation", [*VALIDATION_CUTOFFS, TEST_CUTOFF])
def test_training_labels_end_before_evaluation_starts(evaluation):
    cutoffs = training_cutoffs(evaluation)
    assert cutoffs
    assert max(cutoffs) + timedelta(days=HORIZON_DAYS) <= evaluation


def test_training_set_grows_over_time():
    sizes = [len(training_cutoffs(c)) for c in [*VALIDATION_CUTOFFS, TEST_CUTOFF]]
    assert sizes == sorted(set(sizes))


def test_test_period_is_not_used_for_validation():
    assert max(VALIDATION_CUTOFFS) + timedelta(days=HORIZON_DAYS) <= TEST_CUTOFF
    assert date(2011, 9, 1) == TEST_CUTOFF


def test_seasonal_shift_moves_the_average_rate_but_not_the_ranking():
    probability = np.array([0.2, 0.5, 0.8])
    shifted = apply_shift(probability, seasonal_shift(0.5, 0.4))
    assert shifted[1] == pytest.approx(0.4)
    assert list(np.argsort(shifted)) == [0, 1, 2]


def test_shift_of_zero_is_identity():
    probability = np.array([0.1, 0.9])
    assert apply_shift(probability, 0.0) == pytest.approx(probability)


def test_lift_of_a_perfect_and_a_useless_score():
    y = np.array([1] * 20 + [0] * 80)
    assert lift_at(y, y.astype(float)) == pytest.approx(5.0)
    assert lift_at(y, 1.0 - y) == 0.0
