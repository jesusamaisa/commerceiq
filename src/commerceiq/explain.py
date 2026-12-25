"""SHAP explanations for the served churn model."""

import numpy as np
import pandas as pd
import shap
from sklearn.pipeline import Pipeline

from commerceiq.churn import ChurnModel

MISSING_PREFIX = "missingindicator_"


def contributions(artefact: ChurnModel, frame: pd.DataFrame) -> pd.DataFrame:
    """Return SHAP values per customer and feature. Positive values raise the churn risk.

    Units are log-odds for logistic regression and LightGBM, probability for the forest.
    """
    x, background = frame[artefact.features], artefact.background
    model, names = artefact.model, artefact.features
    if isinstance(model, Pipeline):
        prepare, model = model[:-1], model[-1]
        imputer = artefact.model[0]
        names = [str(n) for n in imputer.get_feature_names_out(artefact.features)]
        x, background = np.asarray(prepare.transform(x)), np.asarray(prepare.transform(background))
    if hasattr(model, "coef_"):
        masker = shap.maskers.Independent(background, max_samples=len(background))
        values = shap.LinearExplainer(model, masker).shap_values(x)
    else:
        values = shap.TreeExplainer(model).shap_values(x)
    values = np.asarray(values)
    if values.ndim == 3:  # forests return one matrix per class
        values = values[:, :, 1]
    table = pd.DataFrame(values, columns=names, index=frame.index)
    # "The value was missing" belongs to the feature it describes.
    owners = [name.removeprefix(MISSING_PREFIX) for name in names]
    return table.T.groupby(owners).sum().T[artefact.features]


def top_reasons(row: pd.Series, count: int = 3) -> list[dict[str, float | str]]:
    """Return the features that move one prediction the most, strongest first."""
    strongest = row.reindex(row.abs().sort_values(ascending=False).index).head(count)
    return [
        {
            "feature": str(name),
            "effect": round(float(value), 4),
            "direction": "raises risk" if value > 0 else "lowers risk",
        }
        for name, value in strongest.items()
    ]
