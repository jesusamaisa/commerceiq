"""A/B testing tools: sample size, analysis, CUPED and a simulation of common mistakes."""

from dataclasses import dataclass

import numpy as np
from scipy import stats

Array = np.ndarray


@dataclass(frozen=True)
class TestResult:
    """Outcome of a two-sided comparison (treatment minus control)."""

    __test__ = False  # not a pytest class

    effect: float
    ci_low: float
    ci_high: float
    p_value: float


def sample_size_two_proportions(
    baseline: float, absolute_lift: float, alpha: float = 0.05, power: float = 0.8
) -> int:
    """Return the customers needed per group to detect `absolute_lift` over `baseline`."""
    treated = baseline + absolute_lift
    if not (0 < baseline < 1 and 0 < treated < 1) or absolute_lift == 0:
        raise ValueError("Rates must lie strictly between 0 and 1 and differ")
    z_alpha, z_power = stats.norm.ppf(1 - alpha / 2), stats.norm.ppf(power)
    pooled = (baseline + treated) / 2
    term = z_alpha * np.sqrt(2 * pooled * (1 - pooled)) + z_power * np.sqrt(
        baseline * (1 - baseline) + treated * (1 - treated)
    )
    return int(np.ceil((term / absolute_lift) ** 2))


def two_proportion_test(
    conversions_control: int, n_control: int, conversions_treated: int, n_treated: int
) -> TestResult:
    """Compare two conversion rates: pooled z-test, unpooled 95% confidence interval."""
    p_c, p_t = conversions_control / n_control, conversions_treated / n_treated
    pooled = (conversions_control + conversions_treated) / (n_control + n_treated)
    se_null = np.sqrt(pooled * (1 - pooled) * (1 / n_control + 1 / n_treated))
    se = np.sqrt(p_c * (1 - p_c) / n_control + p_t * (1 - p_t) / n_treated)
    effect = p_t - p_c
    p_value = 1.0 if se_null == 0 else float(2 * stats.norm.sf(abs(effect) / se_null))
    margin = stats.norm.ppf(0.975) * se
    return TestResult(effect, effect - margin, effect + margin, p_value)


def welch_test(control: Array, treated: Array) -> TestResult:
    """Compare two means without assuming equal variances."""
    result = stats.ttest_ind(treated, control, equal_var=False)
    interval = result.confidence_interval(0.95)
    effect = float(np.mean(treated) - np.mean(control))
    return TestResult(effect, float(interval.low), float(interval.high), float(result.pvalue))


def cuped_adjust(outcome: Array, covariate: Array) -> Array:
    """Remove the part of the outcome explained by a pre-experiment covariate.

    The covariate must be measured before assignment; otherwise it can absorb the effect itself.
    """
    variance = np.var(covariate, ddof=1)
    if variance == 0:
        return outcome
    theta = np.cov(outcome, covariate, ddof=1)[0, 1] / variance
    return outcome - theta * (covariate - np.mean(covariate))


def false_positive_rate_with_peeking(
    rate: float, n_per_group: int, looks: int, runs: int, rng: np.random.Generator
) -> float:
    """Share of A/A tests called significant when results are checked `looks` times."""
    checkpoints = np.linspace(n_per_group / looks, n_per_group, looks).astype(int)
    steps = np.diff(np.concatenate([[0], checkpoints]))
    # Conversions between checkpoints are binomial, so whole experiments simulate at once.
    control = np.cumsum(rng.binomial(steps, rate, size=(runs, looks)), axis=1)
    treated = np.cumsum(rng.binomial(steps, rate, size=(runs, looks)), axis=1)
    pooled = (control + treated) / (2 * checkpoints)
    se = np.sqrt(2 * pooled * (1 - pooled) / checkpoints)
    with np.errstate(divide="ignore", invalid="ignore"):
        z = np.abs(treated - control) / checkpoints / se
    return float(np.mean(np.any(np.nan_to_num(z) > stats.norm.ppf(0.975), axis=1)))
