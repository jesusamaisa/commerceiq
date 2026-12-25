"""Predict which active customers will place no order in the next 90 days.

Time discipline: a model evaluated at cutoff V only learns from cutoffs whose 90-day label
window had already ended by V. The test cutoff is used once, after model selection.
"""

import json
import logging
from dataclasses import dataclass
from datetime import date, timedelta

import joblib
import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler

from commerceiq.clv import fit_bg_nbd
from commerceiq.config import get_settings
from commerceiq.db import read_sql

log = logging.getLogger(__name__)

HORIZON_DAYS = 90
SEED = 42
FEATURES = [
    "recency_days",
    "tenure_days",
    "visits_total",
    "visits_90d",
    "visits_180d",
    "spend_total",
    "spend_90d",
    "spend_180d",
    "mean_visit_value",
    "mean_gap_days",
    "sd_gap_days",
    "active_months",
    "distinct_products",
    "lines_per_order",
    "is_uk",
    "cancellations_total",
]
FIRST_CUTOFF = date(2010, 6, 1)
VALIDATION_CUTOFFS = [date(2010, 12, 1), date(2011, 3, 1), date(2011, 6, 1)]
TEST_CUTOFF = date(2011, 9, 1)
BASELINES = ("recency_rule", "bg_nbd")  # yardsticks, never selected for serving


class RecencyRule(ClassifierMixin, BaseEstimator):
    """What a shop does without a model: the longer the silence, the higher the risk."""

    def fit(self, x: pd.DataFrame, y: pd.Series) -> "RecencyRule":
        """Learn only how recency maps to a probability, on one variable."""
        self.classes_ = np.array([0, 1])
        self.model_ = LogisticRegression().fit(x[["recency_days"]] / 100, y)
        return self

    def predict_proba(self, x: pd.DataFrame) -> np.ndarray:
        """Return class probabilities."""
        return self.model_.predict_proba(x[["recency_days"]] / 100)


class BgNbdChurn(ClassifierMixin, BaseEstimator):
    """Probability of no order from BG/NBD, which sees only order counts and dates."""

    def fit(self, x: pd.DataFrame, y: pd.Series) -> "BgNbdChurn":
        """Fit on purchase histories; the churn label is not used."""
        self.classes_ = np.array([0, 1])
        self.model_ = fit_bg_nbd(*self._history(x))
        return self

    @staticmethod
    def _history(x: pd.DataFrame) -> tuple[pd.Series, pd.Series, pd.Series]:
        """Convert features to (x, t_x, T) in weeks."""
        weeks = x["tenure_days"] / 7
        return x["visits_total"] - 1, weeks - x["recency_days"] / 7, weeks

    def predict_proba(self, x: pd.DataFrame) -> np.ndarray:
        """Approximate P(no order) by treating the expected orders as a Poisson mean."""
        expected = self.model_.expected_orders(HORIZON_DAYS / 7, *self._history(x))
        churn = np.exp(-np.asarray(expected))
        return np.column_stack([1 - churn, churn])


def month_starts(first: date, last: date) -> list[date]:
    """Return the first day of every month from `first` to `last`, inclusive."""
    return [d.date() for d in pd.date_range(first, last, freq="MS")]


def training_cutoffs(evaluation: date) -> list[date]:
    """Return monthly cutoffs whose label window closes on or before `evaluation`."""
    last = evaluation - timedelta(days=HORIZON_DAYS)
    return [c for c in month_starts(FIRST_CUTOFF, evaluation) if c <= last]


def load_snapshot(cutoff: date) -> pd.DataFrame:
    """Return features and labels of active customers as of `cutoff`."""
    query = (get_settings().sql_dir / "features" / "churn_snapshot.sql").read_text(encoding="utf-8")
    frame = read_sql(query, {"cutoff": cutoff.isoformat()})
    return frame.astype(dict.fromkeys(FEATURES, float))


def load_snapshots(cutoffs: list[date]) -> dict[date, pd.DataFrame]:
    """Load several snapshots, keyed by cutoff."""
    return {cutoff: load_snapshot(cutoff) for cutoff in cutoffs}


def candidate_models() -> dict[str, BaseEstimator]:
    """Return every model that takes part in the comparison."""
    logistic = make_pipeline(
        SimpleImputer(strategy="median", add_indicator=True, keep_empty_features=True),
        FunctionTransformer(np.log1p),
        StandardScaler(),
        LogisticRegression(alpha=10.0, max_iter=2000),
    )
    forest = make_pipeline(
        SimpleImputer(strategy="median", add_indicator=True, keep_empty_features=True),
        RandomForestClassifier(
            n_estimators=400, min_samples_leaf=20, max_features=0.4, n_jobs=8, random_state=SEED
        ),
    )
    models: dict[str, BaseEstimator] = {
        "recency_rule": RecencyRule(),
        "bg_nbd": BgNbdChurn(),
        "logistic_regression": logistic,
        "random_forest": forest,
    }
    # A small, deliberate grid: tree size and regularisation matter most on ~20k rows.
    for leaves in (7, 15, 31):
        for min_child in (50, 200):
            models[f"lightgbm_l{leaves}_m{min_child}"] = lgb.LGBMClassifier(
                n_estimators=250,
                learning_rate=0.03,
                num_leaves=leaves,
                min_child_samples=min_child,
                subsample=0.8,
                subsample_freq=1,
                colsample_bytree=0.8,
                reg_lambda=5.0,
                n_jobs=8,
                random_state=SEED,
                verbose=-1,
            )
    return models


def lift_at(y: np.ndarray, score: np.ndarray, share: float = 0.1) -> float:
    """Return the churn rate among the riskiest `share` relative to the overall churn rate."""
    top = np.argsort(-score, kind="stable")[: max(1, int(len(y) * share))]
    return float(y[top].mean() / y.mean())


def score_metrics(y: np.ndarray, probability: np.ndarray) -> dict[str, float]:
    """Return ranking and calibration metrics."""
    y, probability = np.asarray(y), np.asarray(probability)
    return {
        "roc_auc": float(roc_auc_score(y, probability)),
        "pr_auc": float(average_precision_score(y, probability)),
        "brier": float(brier_score_loss(y, probability)),
        "lift_at_10": lift_at(y, probability),
        "mean_predicted": float(probability.mean()),
        "churn_rate": float(y.mean()),
    }


def stack(snapshots: dict[date, pd.DataFrame], cutoffs: list[date]) -> pd.DataFrame:
    """Concatenate the snapshots of several cutoffs."""
    return pd.concat([snapshots[c] for c in cutoffs], ignore_index=True)


def cross_validate(snapshots: dict[date, pd.DataFrame]) -> pd.DataFrame:
    """Evaluate every candidate on each validation cutoff with an expanding window."""
    rows = []
    for cutoff in VALIDATION_CUTOFFS:
        train, valid = stack(snapshots, training_cutoffs(cutoff)), snapshots[cutoff]
        for name, model in candidate_models().items():
            model.fit(train[FEATURES], train["churned"])
            probability = model.predict_proba(valid[FEATURES])[:, 1]
            rows.append(
                {"model": name, "cutoff": cutoff, **score_metrics(valid["churned"], probability)}
            )
    return pd.DataFrame(rows)


def seasonal_shift(train_rate: float, same_season_rate: float) -> float:
    """Return the log-odds shift from the average churn rate to last year's same-season rate."""

    def logit(p: float) -> float:
        return float(np.log(p / (1 - p)))

    return logit(same_season_rate) - logit(train_rate)


def apply_shift(probability: np.ndarray, shift: float) -> np.ndarray:
    """Move probabilities by a constant in log-odds. The ranking does not change."""
    odds = np.clip(probability, 1e-6, 1 - 1e-6)
    odds = odds / (1 - odds) * np.exp(shift)
    return odds / (1 + odds)


def bootstrap_difference(
    y: np.ndarray, first: np.ndarray, second: np.ndarray, runs: int = 1000
) -> dict[str, float]:
    """Return the ROC-AUC difference (first minus second) with a paired 95% interval."""
    rng = np.random.default_rng(SEED)
    differences = []
    for _ in range(runs):
        index = rng.integers(0, len(y), len(y))
        differences.append(
            roc_auc_score(y[index], first[index]) - roc_auc_score(y[index], second[index])
        )
    low, high = np.percentile(differences, [2.5, 97.5])
    return {
        "difference": float(roc_auc_score(y, first) - roc_auc_score(y, second)),
        "ci_low": float(low),
        "ci_high": float(high),
    }


@dataclass
class ChurnModel:
    """The artefact the API loads: the fitted model plus what is needed to use it safely."""

    model: BaseEstimator
    name: str
    features: list[str]
    train_rate: float
    monthly_rates: dict[int, float]  # churn rate of the latest training snapshot per month
    trained_until: str
    feature_ranges: dict[str, tuple[float, float]]
    background: pd.DataFrame  # sample of training rows that explanations are measured against

    def predict(self, frame: pd.DataFrame, month: int) -> np.ndarray:
        """Return churn probabilities, adjusted to the season that starts in `month`."""
        raw = self.model.predict_proba(frame[self.features])[:, 1]
        return apply_shift(raw, seasonal_shift(self.train_rate, self.monthly_rates[month]))


def train_and_evaluate() -> dict:
    """Select a model by time-based validation, test it once, and save it with its report."""
    settings = get_settings()
    cutoffs = sorted({*month_starts(FIRST_CUTOFF, VALIDATION_CUTOFFS[-1]), TEST_CUTOFF})
    snapshots = load_snapshots(cutoffs)
    folds = cross_validate(snapshots)
    summary = folds.groupby("model")[["roc_auc", "pr_auc", "brier", "lift_at_10"]].mean()
    summary["roc_auc_worst_fold"] = folds.groupby("model")["roc_auc"].min()
    summary = summary.sort_values("roc_auc", ascending=False)
    best = next(name for name in summary.index if name not in BASELINES)
    if summary.index[0] != best:
        log.warning("Baseline %s beats every trained model on validation", summary.index[0])
    log.info("Selected %s (mean validation ROC-AUC %.3f)", best, summary.loc[best, "roc_auc"])

    train_dates = training_cutoffs(TEST_CUTOFF)
    train, test = stack(snapshots, train_dates), snapshots[TEST_CUTOFF]
    # Later cutoffs overwrite earlier ones, so each month keeps its most recent known rate.
    monthly_rates = {c.month: float(snapshots[c]["churned"].mean()) for c in train_dates}
    train_rate = float(train["churned"].mean())
    shift = seasonal_shift(train_rate, monthly_rates[TEST_CUTOFF.month])

    # One entry per family; the LightGBM entry is the grid's best on validation.
    best_lgbm = next(name for name in summary.index if name.startswith("lightgbm"))
    contenders = ["recency_rule", "bg_nbd", "logistic_regression", "random_forest", best_lgbm]
    models = candidate_models()
    probabilities, test_rows = {}, []
    for name in contenders:
        model = models[name].fit(train[FEATURES], train["churned"])
        probabilities[name] = model.predict_proba(test[FEATURES])[:, 1]
        test_rows.append({"model": name, **score_metrics(test["churned"], probabilities[name])})
    adjusted = apply_shift(probabilities[best], shift)
    test_rows.append(
        {"model": f"{best} + seasonal shift", **score_metrics(test["churned"], adjusted)}
    )

    y = test["churned"].to_numpy()
    report = {
        "selected_model": best,
        "train_rows": len(train),
        "train_customers": int(train["customer_id"].nunique()),
        "test_rows": len(test),
        "test_cutoff": TEST_CUTOFF.isoformat(),
        "seasonal_shift": shift,
        "validation": summary.reset_index().to_dict("records"),
        "validation_folds": folds.astype({"cutoff": str}).to_dict("records"),
        "test": test_rows,
        "auc_difference_vs": {
            name: bootstrap_difference(y, probabilities[best], probabilities[name])
            for name in contenders
            if name != best
        },
    }

    artefact = ChurnModel(
        model=models[best],
        name=best,
        features=FEATURES,
        train_rate=train_rate,
        monthly_rates=monthly_rates,
        trained_until=max(train_dates).isoformat(),
        feature_ranges={
            f: (float(train[f].quantile(0.001)), float(train[f].quantile(0.999))) for f in FEATURES
        },
        background=train[FEATURES].sample(min(500, len(train)), random_state=SEED),
    )
    settings.model_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(artefact, settings.model_dir / "churn.joblib")
    scored = test.assign(churn_probability=adjusted)
    scored.to_pickle(settings.model_dir / "churn_test_scored.pkl")
    settings.report_dir.mkdir(exist_ok=True)
    (settings.report_dir / "churn_metrics.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8", newline="\n"
    )
    return report
