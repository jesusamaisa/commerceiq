"""Draw the README figures from the saved reports."""

import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap

from commerceiq import plotting as style
from commerceiq.campaign import CampaignAssumptions, policy_curves
from commerceiq.config import get_settings


def _report(name: str) -> dict:
    return json.loads((get_settings().report_dir / f"{name}.json").read_text(encoding="utf-8"))


def _table(name: str) -> pd.DataFrame:
    return pd.read_csv(get_settings().report_dir / "sql" / f"{name}.csv")


def cohort_heatmap() -> None:
    """Draw monthly retention by first-purchase cohort."""
    data = _table("36_cohort_retention")
    data = data[data["month_number"].between(1, 12)]
    grid = data.pivot(index="cohort_month", columns="month_number", values="retention_pct")
    fig, ax = plt.subplots(figsize=(9, 6.5))
    ramp = LinearSegmentedColormap.from_list("blues", style.SEQUENTIAL)
    image = ax.imshow(grid, cmap=ramp, aspect="auto", vmin=0, vmax=50)
    for (row, column), value in np.ndenumerate(grid.to_numpy()):
        if np.isfinite(value):
            ink = "white" if value > 33 else style.INK
            ax.text(column, row, f"{value:.0f}", ha="center", va="center", fontsize=8, color=ink)
    ax.set_xticks(range(grid.shape[1]), grid.columns)
    ax.set_yticks(range(len(grid)), [str(m)[:7] for m in grid.index])
    ax.set(xlabel="Months after first order", ylabel="Month of first order")
    ax.set_title("Customers who order again (% of cohort)")
    ax.grid(False)
    fig.colorbar(image, ax=ax, shrink=0.6, label="% active").outline.set_visible(False)
    style.save(fig, "cohort_retention")


def review_by_delay() -> None:
    """Draw the mean review score by delivery delay."""
    data = _table("23_reviews_by_delay")
    labels = data["delivery"].str.slice(3)
    late = data["delivery"].str.contains("late")
    fig, ax = plt.subplots(figsize=(8, 3.6))
    ax.barh(labels, data["mean_score"], color=np.where(late, style.ORANGE, style.BLUE), height=0.6)
    for i, value in enumerate(data["mean_score"]):
        ax.text(value + 0.05, i, f"{value:.2f}", va="center")
    ax.invert_yaxis()
    ax.set(xlim=(0, 5), xlabel="Mean review score (1-5)")
    ax.set_title("Review scores collapse once a delivery is late")
    ax.grid(axis="y", visible=False)
    style.save(fig, "review_by_delay")


def calibration() -> None:
    """Draw predicted against observed churn before and after the seasonal adjustment."""
    from commerceiq.churn import apply_shift

    scored = pd.read_pickle(get_settings().model_dir / "churn_test_scored.pkl")
    shift = _report("churn_metrics")["seasonal_shift"]
    versions = {
        "Seasonally adjusted": (scored["churn_probability"], style.BLUE),
        "Unadjusted": (apply_shift(scored["churn_probability"].to_numpy(), -shift), style.ORANGE),
    }
    fig, ax = plt.subplots(figsize=(5.6, 5.2))
    ax.plot([0, 1], [0, 1], color=style.MUTED, linewidth=1, linestyle="--")
    for name, (probability, color) in versions.items():
        groups = pd.qcut(pd.Series(np.asarray(probability)), 10, duplicates="drop")
        points = pd.DataFrame({"p": np.asarray(probability), "y": scored["churned"].to_numpy()})
        points = points.groupby(groups, observed=True).mean()
        ax.plot(points["p"], points["y"], marker="o", markersize=7, color=color, label=name)
    ax.set(xlabel="Predicted churn probability", ylabel="Observed churn rate")
    ax.set(xlim=(0, 1), ylim=(0, 1), aspect="equal")
    ax.set_title("Calibration on the test period")
    ax.legend(loc="upper left")
    style.save(fig, "churn_calibration")


def churn_drivers() -> None:
    """Draw mean absolute SHAP values of the served model on the test customers."""
    import joblib

    from commerceiq.explain import contributions

    settings = get_settings()
    scored = pd.read_pickle(settings.model_dir / "churn_test_scored.pkl")
    values = contributions(joblib.load(settings.model_dir / "churn.joblib"), scored)
    strength = values.abs().mean().sort_values().tail(10)
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.barh(strength.index, strength, color=style.BLUE, height=0.6)
    for i, value in enumerate(strength):
        ax.text(value, i, f" {value:.2f}", va="center")
    ax.set(xlabel="Mean |SHAP value| (log-odds)")
    ax.set_title("What moves the churn prediction")
    ax.grid(axis="y", visible=False)
    style.save(fig, "churn_drivers")


def campaign_profit() -> None:
    """Draw profit by share of customers contacted for one viable scenario."""
    scored = pd.read_pickle(get_settings().model_dir / "churn_test_scored.pkl")
    scenario = CampaignAssumptions(save_rate=0.20, discount=0.05)
    curves = policy_curves(scored, scenario)
    curves = curves[curves["share"] <= 0.6]
    fig, ax = plt.subplots(figsize=(8, 4.4))
    ax.axhline(0, color=style.MUTED, linewidth=1)
    series = {
        "highest_expected_profit": ("Highest expected profit", style.BLUE),
        "highest_risk": ("Highest churn risk", style.ORANGE),
        "random": ("Random customers", style.AQUA),
    }
    for column, (label, color) in series.items():
        ax.plot(100 * curves["share"], curves[column], color=color, label=label)
    ax.set(xlabel="Customers contacted (%)", ylabel="Profit over 90 days (£)")
    ax.set_title("Campaign profit by targeting rule (assumed: 20% saved, 5% discount)")
    ax.legend(loc="lower left")
    style.save(fig, "campaign_profit")


def forecast_backtest() -> None:
    """Draw actual orders with the best model's rolling four-week forecasts."""
    settings = get_settings()
    results = pd.read_pickle(settings.model_dir / "forecast_backtest.pkl")
    best = _report("forecast_metrics")["best_model"]
    chosen = results[results["model"] == best]
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(chosen["date"], chosen["actual"], color=style.BLUE, linewidth=1.5, label="Actual")
    ax.plot(
        chosen["date"],
        chosen["forecast"],
        color=style.ORANGE,
        label="Forecast made 1-28 days ahead",
    )
    for origin in chosen["origin"].unique():
        ax.axvline(origin, color=style.GRID, linewidth=1)
    ax.set(ylabel="Orders per day", ylim=(0, None))
    ax.set_title(f"Rolling four-week forecasts ({best.replace('_', ' ')})")
    ax.legend(loc="lower left", ncols=2)
    style.save(fig, "forecast_backtest")


def peeking() -> None:
    """Draw false positive rates by number of interim looks."""
    rates = _report("experiment_metrics")["peeking_false_positive_rate"]
    fig, ax = plt.subplots(figsize=(7, 3.6))
    ax.bar(list(rates), [100 * v for v in rates.values()], color=style.BLUE, width=0.55)
    ax.axhline(5, color=style.ORANGE, linewidth=2)
    ax.text(-0.42, 5.6, "promised 5%", color=style.INK, fontsize=9)
    for i, value in enumerate(rates.values()):
        if i:
            ax.text(i, 100 * value + 0.5, f"{100 * value:.0f}%", ha="center")
    ax.set(xlabel="Times the running test is checked", ylabel="False alarms (%)", ylim=(0, 29))
    ax.set_title("Stopping at the first significant result breaks an A/B test")
    ax.grid(axis="x", visible=False)
    style.save(fig, "peeking")


def draw_all() -> None:
    """Draw every figure."""
    style.use_style()
    for draw in (
        cohort_heatmap,
        review_by_delay,
        calibration,
        churn_drivers,
        campaign_profit,
        forecast_backtest,
        peeking,
    ):
        draw()
