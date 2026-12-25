import numpy as np
import pandas as pd
import pytest

from commerceiq.forecast import (
    METHODS,
    backtest,
    seasonal_naive,
    weekday_average,
    without_black_friday,
)


@pytest.fixture(scope="module")
def series():
    index = pd.date_range("2017-01-09", periods=400, freq="D")
    rng = np.random.default_rng(0)
    level = np.linspace(50, 120, len(index)) * np.where(index.dayofweek >= 5, 0.7, 1.0)
    return pd.Series(rng.poisson(level).astype(float), index=index)


def test_seasonal_naive_repeats_the_last_week(series):
    forecast = seasonal_naive(series, 14)
    assert np.array_equal(forecast[:7], series.to_numpy()[-7:])
    assert np.array_equal(forecast[7:], forecast[:7])


def test_weekday_average_keeps_weekday_order():
    index = pd.date_range("2017-01-09", periods=28, freq="D")
    values = pd.Series(np.tile(np.arange(7.0), 4), index=index)
    assert np.array_equal(weekday_average(values, 7), np.arange(7.0))


@pytest.mark.parametrize("name", METHODS)
def test_every_method_returns_a_plausible_forecast(series, name):
    forecast = METHODS[name](series, 28)
    assert forecast.shape == (28,)
    assert np.all(np.isfinite(forecast))
    assert 60 < forecast.mean() < 180


def test_backtest_never_sees_the_future(series):
    """Changing the last fold's actual values must not change any forecast."""
    changed = series.copy()
    changed.iloc[-28:] = 9999.0
    original, tampered = backtest(series, folds=2), backtest(changed, folds=2)
    assert original["forecast"].to_numpy() == pytest.approx(tampered["forecast"].to_numpy())


def test_black_friday_is_replaced_only_in_that_week(series):
    spiked = series.copy()
    spiked["2017-11-24"] = 1000.0
    cleaned = without_black_friday(spiked)
    assert cleaned["2017-11-24"] < 200
    outside = cleaned.index < "2017-11-24"
    assert cleaned[outside].equals(spiked[outside])
