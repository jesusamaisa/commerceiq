"""Customer lifetime value with the BG/NBD and Gamma-Gamma models.

BG/NBD (Fader, Hardie & Lee, 2005) models how often customers buy and when they silently
leave. Gamma-Gamma (Fader & Hardie, 2013) models how much they spend per order. Both are
fitted here by maximum likelihood; the tests recover known parameters from simulated data.

Notation used by the papers and by this module, per customer:
    x    number of repeat orders (first order excluded)
    t_x  age at the last order
    T    age at the end of the observation window
    m    mean value of the repeat orders
"""

from dataclasses import dataclass

import numpy as np
from scipy.optimize import minimize
from scipy.special import gammaln, hyp2f1

Array = np.ndarray


@dataclass(frozen=True)
class BgNbd:
    """Fitted BG/NBD parameters. Time is measured in the unit used for fitting."""

    r: float
    alpha: float
    a: float
    b: float

    def _dropout_odds(self, x: Array, t_x: Array, t: Array) -> Array:
        """Odds that a customer left right after the last order. Zero when x = 0."""
        x, t_x, t = np.broadcast_arrays(*(np.asarray(v, dtype=float) for v in (x, t_x, t)))
        odds = np.zeros(x.shape)
        repeat = x > 0
        ratio = (self.alpha + t[repeat]) / (self.alpha + t_x[repeat])
        odds[repeat] = self.a / (self.b + x[repeat] - 1) * ratio ** (self.r + x[repeat])
        return odds

    def probability_alive(self, x: Array, t_x: Array, t: Array) -> Array:
        """Return the probability that each customer is still active at the end of the window."""
        return 1 / (1 + self._dropout_odds(x, t_x, t))

    def expected_orders(self, horizon: float, x: Array, t_x: Array, t: Array) -> Array:
        """Return the expected number of orders in the next `horizon` time units."""
        x, t_x, t = (np.asarray(v, dtype=float) for v in (x, t_x, t))
        r, alpha, a, b = self.r, self.alpha, self.a, self.b
        z = horizon / (alpha + t + horizon)
        growth = ((alpha + t) / (alpha + t + horizon)) ** (r + x)
        numerator = 1 - growth * hyp2f1(r + x, b + x, a + b + x - 1, z)
        return (a + b + x - 1) / (a - 1) * numerator / (1 + self._dropout_odds(x, t_x, t))


@dataclass(frozen=True)
class GammaGamma:
    """Fitted Gamma-Gamma parameters."""

    p: float
    q: float
    gamma: float

    def expected_order_value(self, x: Array, m: Array) -> Array:
        """Return the expected value per order, pulled toward the average for sparse customers."""
        x, m = np.asarray(x, dtype=float), np.asarray(m, dtype=float)
        return self.p * (self.gamma + x * m) / (self.p * x + self.q - 1)


def _maximise(negative_log_likelihood, n_params: int) -> Array:
    """Minimise over log-parameters (keeps them positive) from several starting points."""
    best = None
    for start in (0.0, -1.0, 1.0):
        result = minimize(
            negative_log_likelihood,
            np.full(n_params, start),
            method="Nelder-Mead",
            options={"maxiter": 6000, "maxfev": 6000, "xatol": 1e-6, "fatol": 1e-8},
        )
        if np.isfinite(result.fun) and (best is None or result.fun < best.fun):
            best = result
    if best is None or not best.success:
        raise RuntimeError("Maximum likelihood fit did not converge")
    return np.exp(best.x)


def fit_bg_nbd(x: Array, t_x: Array, t: Array) -> BgNbd:
    """Fit BG/NBD. Scale time so that typical ages are around 10-100 (weeks work well)."""
    x, t_x, t = (np.asarray(v, dtype=float) for v in (x, t_x, t))
    # Customers with identical histories contribute the same term; fit on unique rows.
    rows, weights = np.unique(np.column_stack([x, t_x, t]), axis=0, return_counts=True)
    x, t_x, t = rows.T
    repeat = x > 0

    def nll(log_params: Array) -> float:
        r, alpha, a, b = np.exp(log_params)
        if not np.all(np.isfinite([r, alpha, a, b])) or max(r, alpha, a, b) > 1e6:
            return np.inf
        common = (
            gammaln(r + x)
            - gammaln(r)
            + r * np.log(alpha)
            + gammaln(a + b)
            + gammaln(b + x)
            - gammaln(b)
            - gammaln(a + b + x)
        )
        still_alive = -(r + x) * np.log(alpha + t)
        dropped = np.full_like(still_alive, -np.inf)
        dropped[repeat] = (
            np.log(a) - np.log(b + x[repeat] - 1) - (r + x[repeat]) * np.log(alpha + t_x[repeat])
        )
        value = -np.sum(weights * (common + np.logaddexp(still_alive, dropped))) / weights.sum()
        return value if np.isfinite(value) else np.inf

    return BgNbd(*(float(v) for v in _maximise(nll, 4)))


def fit_gamma_gamma(x: Array, m: Array) -> GammaGamma:
    """Fit Gamma-Gamma on customers with at least one repeat order and positive spend."""
    x, m = np.asarray(x, dtype=float), np.asarray(m, dtype=float)
    if np.any(x <= 0) or np.any(m <= 0):
        raise ValueError("Gamma-Gamma needs x > 0 and m > 0 for every customer")
    # Fit in units of the mean so that the starting points suit any currency.
    scale = m.mean()
    m = m / scale

    def nll(log_params: Array) -> float:
        p, q, gamma = np.exp(log_params)
        if not np.all(np.isfinite([p, q, gamma])) or max(p, q, gamma) > 1e6:
            return np.inf
        value = -np.mean(
            gammaln(p * x + q)
            - gammaln(p * x)
            - gammaln(q)
            + q * np.log(gamma)
            + (p * x - 1) * np.log(m)
            + p * x * np.log(x)
            - (p * x + q) * np.log(gamma + x * m)
        )
        return value if np.isfinite(value) else np.inf

    p, q, gamma = _maximise(nll, 3)
    return GammaGamma(float(p), float(q), float(gamma * scale))


def simulate_bg_nbd(
    n: int, params: BgNbd, window: float, rng: np.random.Generator
) -> tuple[Array, Array, Array]:
    """Simulate customers from known parameters. Returns x, t_x and T."""
    rate = rng.gamma(params.r, 1 / params.alpha, n)
    dropout = rng.beta(params.a, params.b, n)
    age = rng.uniform(window / 2, window, n)
    x, t_x = np.zeros(n), np.zeros(n)
    for i in range(n):
        clock = 0.0
        while True:
            clock += rng.exponential(1 / rate[i])
            if clock > age[i]:
                break
            x[i] += 1
            t_x[i] = clock
            if rng.random() < dropout[i]:
                break
    return x, t_x, age
