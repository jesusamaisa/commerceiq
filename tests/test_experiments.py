import numpy as np
import pytest
from statsmodels.stats.power import NormalIndPower
from statsmodels.stats.proportion import proportion_effectsize, proportions_ztest

from commerceiq.experiments import (
    cuped_adjust,
    false_positive_rate_with_peeking,
    sample_size_two_proportions,
    two_proportion_test,
    welch_test,
)


def test_sample_size_agrees_with_statsmodels():
    ours = sample_size_two_proportions(0.10, 0.02)
    reference = NormalIndPower().solve_power(
        proportion_effectsize(0.12, 0.10), power=0.8, alpha=0.05
    )
    assert ours == pytest.approx(reference, rel=0.01)


@pytest.mark.parametrize(("baseline", "lift"), [(0.0, 0.1), (0.95, 0.1), (0.2, 0.0)])
def test_sample_size_rejects_impossible_input(baseline, lift):
    with pytest.raises(ValueError):
        sample_size_two_proportions(baseline, lift)


def test_two_proportion_test_agrees_with_statsmodels():
    result = two_proportion_test(200, 2000, 250, 2000)
    assert result.p_value == pytest.approx(proportions_ztest([250, 200], [2000, 2000])[1])
    assert result.effect == pytest.approx(0.025)
    assert result.ci_low < result.effect < result.ci_high


def test_two_proportion_test_without_any_conversion():
    assert two_proportion_test(0, 100, 0, 100).p_value == 1.0


def test_cuped_keeps_the_effect_and_narrows_the_interval():
    rng = np.random.default_rng(3)
    before = rng.normal(100, 20, 20_000)
    treated = rng.random(len(before)) < 0.5
    after = before + rng.normal(0, 10, len(before)) + 2.0 * treated
    plain = welch_test(after[~treated], after[treated])
    adjusted_values = cuped_adjust(after, before)
    adjusted = welch_test(adjusted_values[~treated], adjusted_values[treated])
    assert adjusted.effect == pytest.approx(2.0, abs=0.5)
    assert adjusted.ci_high - adjusted.ci_low < 0.6 * (plain.ci_high - plain.ci_low)


def test_cuped_with_constant_covariate_changes_nothing():
    outcome = np.array([1.0, 2.0, 3.0])
    assert np.array_equal(cuped_adjust(outcome, np.ones(3)), outcome)


def test_peeking_inflates_false_positives():
    rng = np.random.default_rng(4)
    once = false_positive_rate_with_peeking(0.1, 5000, 1, 20_000, rng)
    ten_times = false_positive_rate_with_peeking(0.1, 5000, 10, 20_000, rng)
    assert once == pytest.approx(0.05, abs=0.01)
    assert ten_times > 0.15
