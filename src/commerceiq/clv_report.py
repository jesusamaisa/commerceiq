"""Check the CLV models on a nine-month holdout period."""

import json
from datetime import date

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from commerceiq.clv import fit_bg_nbd, fit_gamma_gamma
from commerceiq.config import get_settings
from commerceiq.db import read_sql

CUTOFF, HOLDOUT_END = date(2011, 3, 1), date(2011, 12, 1)


def top_decile_capture(score: np.ndarray, revenue: np.ndarray) -> float:
    """Return the share of holdout revenue that comes from the 10% ranked highest."""
    top = np.argsort(-score, kind="stable")[: len(score) // 10]
    return float(revenue[top].sum() / revenue.sum())


def run() -> dict:
    """Fit on the past, compare with the holdout and simple baselines, and save the report."""
    settings = get_settings()
    query = (settings.sql_dir / "features" / "purchase_history.sql").read_text(encoding="utf-8")
    frame = read_sql(query, {"cutoff": CUTOFF.isoformat(), "holdout_end": HOLDOUT_END.isoformat()})
    numeric = frame.columns.drop("customer_id")
    frame[numeric] = frame[numeric].astype(float)
    weeks = (HOLDOUT_END - CUTOFF).days / 7
    history = frame["repeat_visits"], frame["last_visit_age"], frame["age"]

    frequency = fit_bg_nbd(*history)
    expected = np.asarray(frequency.expected_orders(weeks, *history))
    repeat = frame["repeat_visits"] > 0
    value = fit_gamma_gamma(
        frame.loc[repeat, "repeat_visits"], frame.loc[repeat, "mean_repeat_value"]
    )
    per_visit = value.expected_order_value(
        frame["repeat_visits"], frame["mean_repeat_value"].fillna(0)
    )
    frame["predicted_visits"] = expected
    frame["predicted_spend"] = expected * per_visit
    frame["probability_alive"] = frequency.probability_alive(*history)

    actual = frame["holdout_visits"].to_numpy()
    # Baseline: everybody keeps buying at the pace seen so far.
    same_pace = ((frame["repeat_visits"] + 1) / frame["age"].clip(lower=1) * weeks).to_numpy()
    revenue = frame["holdout_spend"].to_numpy()
    report = {
        "cutoff": CUTOFF.isoformat(),
        "holdout_end": HOLDOUT_END.isoformat(),
        "customers": len(frame),
        "bg_nbd": vars(frequency),
        "gamma_gamma": vars(value),
        "visits": {
            "actual_total": float(actual.sum()),
            "bg_nbd_total": float(expected.sum()),
            "same_pace_total": float(same_pace.sum()),
            "bg_nbd_mae": float(np.abs(actual - expected).mean()),
            "same_pace_mae": float(np.abs(actual - same_pace).mean()),
            "bg_nbd_spearman": float(spearmanr(actual, expected).statistic),
            "same_pace_spearman": float(spearmanr(actual, same_pace).statistic),
        },
        "spend": {
            "actual_total": float(revenue.sum()),
            "predicted_total": float(frame["predicted_spend"].sum()),
            "top_decile_share_model": top_decile_capture(
                frame["predicted_spend"].to_numpy(), revenue
            ),
            "top_decile_share_past_spend": top_decile_capture(
                frame["past_spend"].to_numpy(), revenue
            ),
            "top_decile_share_perfect": top_decile_capture(revenue, revenue),
        },
    }
    decile = pd.qcut(frame["predicted_visits"].rank(method="first"), 10, labels=range(1, 11))
    calibration = frame.groupby(decile, observed=True)[
        ["predicted_visits", "holdout_visits"]
    ].mean()
    report["calibration_by_decile"] = (
        calibration.rename_axis("decile").reset_index().astype(float).to_dict("records")
    )
    (settings.report_dir / "clv_metrics.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8", newline="\n"
    )
    return report
