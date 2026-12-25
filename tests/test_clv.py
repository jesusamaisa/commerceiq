import numpy as np
import pytest

from commerceiq.clv import BgNbd, GammaGamma, fit_bg_nbd, fit_gamma_gamma, simulate_bg_nbd

TRUE = BgNbd(r=0.8, alpha=8.0, a=0.9, b=3.0)


@pytest.fixture(scope="module")
def simulated():
    return simulate_bg_nbd(12_000, TRUE, window=78, rng=np.random.default_rng(0))


def test_bg_nbd_recovers_known_parameters(simulated):
    fitted = fit_bg_nbd(*simulated)
    assert fitted.r == pytest.approx(TRUE.r, rel=0.1)
    assert fitted.alpha == pytest.approx(TRUE.alpha, rel=0.12)
    # a and b are only weakly identified one by one; the mean dropout rate is what matters.
    assert fitted.a / (fitted.a + fitted.b) == pytest.approx(TRUE.a / (TRUE.a + TRUE.b), rel=0.1)


def test_expected_orders_match_simulated_future():
    """Split simulated histories at week 52 and compare the forecast with what follows."""
    rng = np.random.default_rng(1)
    n, split, horizon = 40_000, 52.0, 26.0
    rate, dropout = rng.gamma(TRUE.r, 1 / TRUE.alpha, n), rng.beta(TRUE.a, TRUE.b, n)
    x, t_x, future = np.zeros(n), np.zeros(n), np.zeros(n)
    for i in range(n):
        clock = 0.0
        while (clock := clock + rng.exponential(1 / rate[i])) <= split + horizon:
            if clock <= split:
                x[i], t_x[i] = x[i] + 1, clock
            else:
                future[i] += 1
            if rng.random() < dropout[i]:
                break
    expected = TRUE.expected_orders(horizon, x, t_x, np.full(n, split))
    assert expected.sum() == pytest.approx(future.sum(), rel=0.03)
    frequent = x >= 5
    assert expected[frequent].sum() == pytest.approx(future[frequent].sum(), rel=0.05)


def test_customer_without_repeat_order_counts_as_alive():
    assert TRUE.probability_alive([0], [0], [50]) == pytest.approx([1.0])


def test_long_silence_lowers_probability_alive():
    recent, silent = TRUE.probability_alive([5, 5], [48, 10], [50, 50])
    assert silent < recent


def test_gamma_gamma_recovers_mean_spend():
    rng = np.random.default_rng(2)
    p, q, gamma = 6.0, 4.0, 15.0
    x = rng.integers(1, 15, 15_000)
    nu = rng.gamma(q, 1 / gamma, len(x))
    m = rng.gamma(p * x, 1 / (nu * x))
    fitted = fit_gamma_gamma(x, m)
    truth = GammaGamma(p, q, gamma)
    assert fitted.expected_order_value([3], [40.0]) == pytest.approx(
        truth.expected_order_value([3], [40.0]), rel=0.05
    )


def test_gamma_gamma_rejects_customers_without_repeat_orders():
    with pytest.raises(ValueError, match="x > 0"):
        fit_gamma_gamma([0, 1], [10.0, 10.0])
