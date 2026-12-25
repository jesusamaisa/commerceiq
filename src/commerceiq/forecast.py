"""Forecast daily marketplace orders four weeks ahead and compare methods on rolling origins."""

import json
import warnings
from datetime import date

import lightgbm as lgb
import numpy as np
import pandas as pd
from statsmodels.tsa.exponential_smoothing.ets import ETSModel
from statsmodels.tsa.statespace.sarimax import SARIMAX

from commerceiq.config import get_settings
from commerceiq.db import read_sql

HORIZON = 28
SEASON = 7
FOLDS = 8
# Sales start on 5 January 2017. The export thins out from 22 August 2018 (order counts fall to
# nearly zero within a week while the platform kept running), so the series stops before that.
START, END = date(2017, 1, 9), date(2018, 8, 19)
BLACK_FRIDAY = pd.Timestamp("2017-11-24")


def load_daily_orders() -> pd.Series:
    """Return orders per day, with zero for days without orders."""
    frame = read_sql(
        """
        SELECT d.date_day, count(o.order_id)::float AS orders
        FROM marketplace.dim_date AS d
        LEFT JOIN marketplace.fact_orders AS o
            ON o.purchase_date = d.date_day AND o.is_valid_sale
        WHERE d.date_day BETWEEN CAST(:start AS date) AND CAST(:end AS date)
        GROUP BY d.date_day
        ORDER BY d.date_day
        """,
        {"start": START.isoformat(), "end": END.isoformat()},
    )
    index = pd.DatetimeIndex(frame["date_day"], freq="D")
    return pd.Series(frame["orders"].to_numpy(), index=index, name="orders")


def without_black_friday(history: pd.Series) -> pd.Series:
    """Replace the week from Black Friday with the mean of the same weekdays around it.

    One promotion that will not repeat inside the horizon would otherwise bend every trend.
    """
    cleaned = history.copy()
    for day in pd.date_range(BLACK_FRIDAY, periods=5):
        neighbours = [day + pd.Timedelta(weeks=w) for w in (-3, -2, 2, 3)]
        known = [cleaned[n] for n in neighbours if n in cleaned.index]
        if day in cleaned.index and known:
            cleaned[day] = np.mean(known)
    return cleaned


def seasonal_naive(history: pd.Series, horizon: int = HORIZON) -> np.ndarray:
    """Repeat the last observed week."""
    return np.resize(history.to_numpy()[-SEASON:], horizon)


def weekday_average(history: pd.Series, horizon: int = HORIZON, weeks: int = 4) -> np.ndarray:
    """Repeat the average week of the last `weeks` weeks."""
    recent = history.to_numpy()[-SEASON * weeks :].reshape(weeks, SEASON)
    return np.resize(recent.mean(axis=0), horizon)


def exponential_smoothing(history: pd.Series, horizon: int = HORIZON) -> np.ndarray:
    """Forecast with a damped trend and weekly seasonality on the log scale."""
    model = ETSModel(
        np.log1p(history),
        error="add",
        trend="add",
        damped_trend=True,
        seasonal="add",
        seasonal_periods=SEASON,
    )
    return np.expm1(model.fit(disp=False).forecast(horizon).to_numpy())


def sarima(history: pd.Series, horizon: int = HORIZON) -> np.ndarray:
    """Forecast with a seasonal ARIMA on the log scale."""
    model = SARIMAX(np.log1p(history), order=(1, 1, 1), seasonal_order=(0, 1, 1, SEASON))
    return np.expm1(model.fit(disp=False).forecast(horizon).to_numpy())


def _lag_features(history: pd.Series, horizon: int) -> pd.DataFrame:
    """Build features that are known `horizon` days ahead for every day and the future."""
    index = pd.date_range(history.index[0], periods=len(history) + horizon, freq="D")
    y = np.log1p(history).reindex(index)
    shifted = y.shift(horizon)
    level = shifted.rolling(28).mean()
    return pd.DataFrame(
        {
            "level": level,
            "momentum": shifted.rolling(7).mean() - level,
            "same_weekday": y.shift(horizon + (-horizon % SEASON)) - level,
            "weekday": index.dayofweek,
        },
        index=index,
    )


def lightgbm_direct(history: pd.Series, horizon: int = HORIZON) -> np.ndarray:
    """Forecast the change from the recent level, using only lags older than the horizon.

    Trees cannot extrapolate a trend, so the target is the difference to a trailing mean.
    """
    features = _lag_features(history, horizon)
    target = np.log1p(history) - features["level"].iloc[: len(history)]
    train = features.iloc[: len(history)].assign(target=target).dropna()
    model = lgb.LGBMRegressor(
        n_estimators=150, learning_rate=0.05, num_leaves=7, min_child_samples=20, verbose=-1
    ).fit(train.drop(columns="target"), train["target"])
    future = features.iloc[len(history) :]
    return np.expm1(model.predict(future) + future["level"].to_numpy())


METHODS = {
    "seasonal_naive": seasonal_naive,
    "weekday_average": weekday_average,
    "exponential_smoothing": exponential_smoothing,
    "sarima": sarima,
    "lightgbm": lightgbm_direct,
}


def backtest(series: pd.Series, folds: int = FOLDS) -> pd.DataFrame:
    """Forecast `folds` consecutive four-week blocks, each from data before the block only."""
    rows = []
    for fold in range(folds):
        origin = len(series) - HORIZON * (folds - fold)
        history, actual = without_black_friday(series[:origin]), series[origin : origin + HORIZON]
        for name, method in METHODS.items():
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                prediction = np.clip(method(history), 0, None)
            rows.append(
                pd.DataFrame(
                    {
                        "fold": fold,
                        "origin": actual.index[0],
                        "date": actual.index,
                        "model": name,
                        "actual": actual.to_numpy(),
                        "forecast": prediction,
                    }
                )
            )
    return pd.concat(rows, ignore_index=True)


def summarise(results: pd.DataFrame, scale: float) -> pd.DataFrame:
    """Return daily and four-week-total errors per model. `scale` is the MASE denominator."""
    results = results.assign(error=results["forecast"] - results["actual"])
    grouped = results.groupby("model")
    totals = results.groupby(["model", "fold"])[["actual", "forecast"]].sum()
    total_error = (totals["forecast"] - totals["actual"]).abs() / totals["actual"]
    table = pd.DataFrame(
        {
            "mae": grouped["error"].apply(lambda e: e.abs().mean()),
            "rmse": grouped["error"].apply(lambda e: np.sqrt((e**2).mean())),
            "wape_pct": 100
            * grouped["error"].apply(lambda e: e.abs().sum())
            / grouped["actual"].sum(),
            "bias_pct": 100 * grouped["error"].sum() / grouped["actual"].sum(),
            "total_error_pct": 100 * total_error.groupby("model").mean(),
            "worst_total_error_pct": 100 * total_error.groupby("model").max(),
        }
    )
    table["mase"] = table["mae"] / scale
    return table.sort_values("wape_pct")


def interval_coverage(results: pd.DataFrame, model: str, level: float = 0.8) -> dict[str, float]:
    """Build intervals from the relative errors of earlier folds and check them on later ones."""
    chosen = results[results["model"] == model]
    inside, days = 0, 0
    for fold in range(3, chosen["fold"].max() + 1):
        past, now = chosen[chosen["fold"] < fold], chosen[chosen["fold"] == fold]
        ratio = past["actual"] / past["forecast"]
        low, high = ratio.quantile([(1 - level) / 2, (1 + level) / 2])
        inside += now["actual"].between(now["forecast"] * low, now["forecast"] * high).sum()
        days += len(now)
    return {"nominal": level, "observed": float(inside / days), "days": int(days)}


def run() -> dict:
    """Backtest every method, forecast the next four weeks, and save the report."""
    settings = get_settings()
    series = load_daily_orders()
    results = backtest(series)
    first_origin = len(series) - HORIZON * FOLDS
    scale = float(series[:first_origin].diff(SEASON).abs().mean())
    table = summarise(results, scale)
    best = str(table.index[0])

    final = np.clip(METHODS[best](without_black_friday(series)), 0, None)
    chosen = results[results["model"] == best]
    low, high = (chosen["actual"] / chosen["forecast"]).quantile([0.1, 0.9])
    future = pd.DataFrame(
        {
            "date": pd.date_range(series.index[-1] + pd.Timedelta(days=1), periods=HORIZON),
            "forecast": final.round(1),
            "low_80": (final * low).round(1),
            "high_80": (final * high).round(1),
        }
    )
    future.to_csv(settings.report_dir / "forecast.csv", index=False, lineterminator="\n")
    results.to_pickle(settings.model_dir / "forecast_backtest.pkl")
    report = {
        "horizon_days": HORIZON,
        "folds": FOLDS,
        "first_test_day": str(results["date"].min().date()),
        "last_test_day": str(results["date"].max().date()),
        "best_model": best,
        "models": table.reset_index().to_dict("records"),
        "interval_80": interval_coverage(results, best),
    }
    (settings.report_dir / "forecast_metrics.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8", newline="\n"
    )
    return report
