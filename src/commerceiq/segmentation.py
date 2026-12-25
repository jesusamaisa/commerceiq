"""Compare clustering methods with a hand-written RFM rule for customer segmentation.

A high silhouette score does not make segments useful. Each method is therefore also judged on
stability (do the same groups come back on resampled data?) and on usefulness (how much of the
customers' *future* spending do the groups explain?).
"""

import json

import numpy as np
import pandas as pd
from sklearn.cluster import HDBSCAN, AgglomerativeClustering, KMeans
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.mixture import GaussianMixture
from sklearn.preprocessing import StandardScaler

from commerceiq.churn import SEED, TEST_CUTOFF, load_snapshot
from commerceiq.config import get_settings

RFM = ["recency_days", "visits_total", "spend_total"]


def rfm_rule(frame: pd.DataFrame) -> pd.Series:
    """Assign the rule-based segments used in `sql/analysis/39_rfm_segments.sql`."""

    def quintile(values: pd.Series) -> pd.Series:
        return np.ceil(values.rank(method="first") / len(values) * 5)

    recency, frequency = quintile(-frame["recency_days"]), quintile(frame["visits_total"])
    conditions = [
        (recency >= 4) & (frequency >= 4),
        (recency >= 3) & (frequency >= 3),
        recency >= 4,
        frequency >= 3,
        recency == 3,
    ]
    names = ["Champions", "Loyal", "New or promising", "At risk", "Needs attention"]
    return pd.Series(np.select(conditions, names, default="Lost"), index=frame.index)


def explained_variance(labels: np.ndarray, outcome: np.ndarray) -> float:
    """Return eta squared: the share of outcome variance that lies between the groups."""
    frame = pd.DataFrame({"label": labels, "y": outcome})
    grouped = frame.groupby("label")["y"].transform("mean")
    return float(
        ((grouped - frame["y"].mean()) ** 2).sum() / ((frame["y"] - frame["y"].mean()) ** 2).sum()
    )


def cluster(name: str, x: np.ndarray, k: int, seed: int = SEED) -> np.ndarray:
    """Return cluster labels for one method."""
    if name == "kmeans":
        return KMeans(k, n_init=10, random_state=seed).fit_predict(x)
    if name == "gaussian_mixture":
        return GaussianMixture(k, n_init=3, random_state=seed).fit_predict(x)
    if name == "hierarchical":
        return AgglomerativeClustering(k).fit_predict(x)
    if name == "hdbscan":
        return HDBSCAN(min_cluster_size=50, copy=True).fit_predict(x)
    raise ValueError(f"Unknown method: {name}")


def stability(name: str, x: np.ndarray, k: int, runs: int = 8) -> float:
    """Return the mean agreement (ARI) between clusterings of overlapping 80% samples."""
    rng = np.random.default_rng(SEED)
    scores = []
    for _ in range(runs):
        first = rng.choice(len(x), int(0.8 * len(x)), replace=False)
        second = rng.choice(len(x), int(0.8 * len(x)), replace=False)
        labels_a = pd.Series(cluster(name, x[first], k), index=first)
        labels_b = pd.Series(cluster(name, x[second], k), index=second)
        shared = labels_a.index.intersection(labels_b.index)
        scores.append(adjusted_rand_score(labels_a[shared], labels_b[shared]))
    return float(np.mean(scores))


def run() -> dict:
    """Compare the methods and save the report."""
    frame = load_snapshot(TEST_CUTOFF)
    x = StandardScaler().fit_transform(np.log1p(frame[RFM]))
    future = np.log1p(frame["future_spend"].to_numpy())

    silhouettes = {k: float(silhouette_score(x, cluster("kmeans", x, k))) for k in range(2, 9)}
    # Two clusters nearly always score best but say little, so compare at the rule's group count.
    k = rfm_rule(frame).nunique()
    rows = [
        {
            "method": "rfm_rule",
            "groups": k,
            "unassigned_pct": 0.0,
            "silhouette": float(silhouette_score(x, rfm_rule(frame))),
            "stability_ari": None,
            "future_spend_explained": explained_variance(rfm_rule(frame).to_numpy(), future),
        }
    ]
    for name in ("kmeans", "gaussian_mixture", "hierarchical", "hdbscan"):
        labels = cluster(name, x, k)
        assigned = labels >= 0
        groups = len(set(labels[assigned]))
        rows.append(
            {
                "method": name,
                "groups": groups,
                "unassigned_pct": float(100 * (~assigned).mean()),
                "silhouette": float(silhouette_score(x[assigned], labels[assigned]))
                if groups > 1
                else None,
                "stability_ari": stability(name, x, k),
                "future_spend_explained": explained_variance(labels, future),
            }
        )
    profile = (
        frame.assign(segment=cluster("kmeans", x, k))
        .groupby("segment")
        .agg(
            customers=("customer_id", "size"),
            recency_days=("recency_days", "median"),
            visits=("visits_total", "median"),
            spent=("spend_total", "median"),
            churn_rate=("churned", "mean"),
            future_spend=("future_spend", "mean"),
        )
        .sort_values("spent", ascending=False)
        .reset_index(drop=True)
    )
    report = {
        "customers": len(frame),
        "kmeans_silhouette_by_k": silhouettes,
        "comparison": rows,
        "kmeans_profile": profile.to_dict("records"),
    }
    (get_settings().report_dir / "segmentation_metrics.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8", newline="\n"
    )
    return report
