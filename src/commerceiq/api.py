"""HTTP API for churn risk, campaign planning and the sales forecast."""

import csv
from datetime import date, timedelta
from functools import lru_cache
from typing import Annotated, Literal

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException, Path, Query
from pydantic import BaseModel, Field, model_validator
from sqlalchemy.exc import OperationalError

from commerceiq import __version__
from commerceiq.campaign import CampaignAssumptions, customer_profit, quarterly_value
from commerceiq.churn import FEATURES, HORIZON_DAYS, ChurnModel, load_snapshot
from commerceiq.config import get_settings
from commerceiq.db import read_sql
from commerceiq.explain import contributions, top_reasons

app = FastAPI(
    title="CommerceIQ API",
    version=__version__,
    description="Churn risk, campaign planning and sales forecasts for an online retailer.",
)


@lru_cache(maxsize=1)
def get_model() -> ChurnModel:
    """Load the trained model once per process."""
    path = get_settings().model_dir / "churn.joblib"
    if not path.exists():
        raise HTTPException(503, "No trained model found. Run `commerceiq train` first.")
    return joblib.load(path)


@lru_cache(maxsize=8)
def get_snapshot(as_of: date) -> pd.DataFrame:
    """Load the features of all active customers on one day. The data is historical, so cache it."""
    return load_snapshot(as_of).set_index("customer_id")


class CustomerFeatures(BaseModel):
    """What the shop knows about one customer on the scoring date."""

    recency_days: int = Field(ge=0, le=180, description="Days since the last order (max. 180)")
    tenure_days: int = Field(ge=0, description="Days since the first order")
    visits_total: int = Field(ge=1, description="Days with at least one order")
    visits_90d: int = Field(ge=0)
    visits_180d: int = Field(ge=1)
    spend_total: float = Field(gt=0)
    spend_90d: float = Field(ge=0)
    spend_180d: float = Field(gt=0)
    mean_visit_value: float = Field(gt=0)
    mean_gap_days: float | None = Field(None, ge=0, description="Empty for one-time buyers")
    sd_gap_days: float | None = Field(None, ge=0, description="Empty below three visits")
    active_months: int = Field(ge=1)
    distinct_products: int = Field(ge=1)
    lines_per_order: float = Field(ge=1)
    is_uk: bool
    cancellations_total: int = Field(0, ge=0)

    @model_validator(mode="after")
    def check_consistency(self) -> "CustomerFeatures":
        """Reject histories that contradict themselves."""
        if not self.visits_90d <= self.visits_180d <= self.visits_total:
            raise ValueError("visits_90d <= visits_180d <= visits_total must hold")
        if self.recency_days > self.tenure_days:
            raise ValueError("recency_days cannot exceed tenure_days")
        if self.recency_days < 90 and self.visits_90d == 0:
            raise ValueError("an order in the last 90 days must be counted in visits_90d")
        return self


class ChurnRequest(BaseModel):
    """A customer and the month in which the 90-day window starts."""

    month: int = Field(ge=1, le=12, description="Calendar month of the scoring date")
    customer: CustomerFeatures


class Reason(BaseModel):
    """One feature's push on a prediction."""

    feature: str
    effect: float
    direction: Literal["raises risk", "lowers risk"]


class ChurnResponse(BaseModel):
    """Churn risk with its main drivers."""

    churn_probability: float
    horizon_days: int
    reasons: list[Reason]
    outside_training_range: list[str]
    model: str


class CampaignRequest(BaseModel):
    """Economics of a retention offer."""

    contact_cost: float = Field(2.0, ge=0)
    margin: float = Field(0.30, gt=0, lt=1)
    discount: float = Field(0.10, ge=0, lt=1)
    save_rate: float = Field(0.10, ge=0, le=1)
    redemption_rate: float = Field(0.50, ge=0, le=1)


class CampaignResponse(BaseModel):
    """Whom to contact under the given assumptions."""

    active_customers: int
    contact: int
    expected_profit: float
    profit_if_everyone_contacted: float
    top_customers: list[str]


def score(frame: pd.DataFrame, month: int) -> list[ChurnResponse]:
    """Score customers and attach reasons and range warnings."""
    model = get_model()
    probabilities, effects = model.predict(frame, month), contributions(model, frame)
    responses = []
    for position in range(len(frame)):
        row = frame.iloc[position]
        outside = [
            name
            for name, (low, high) in model.feature_ranges.items()
            if pd.notna(row[name]) and not low <= row[name] <= high
        ]
        responses.append(
            ChurnResponse(
                churn_probability=round(float(probabilities[position]), 4),
                horizon_days=HORIZON_DAYS,
                reasons=[Reason(**r) for r in top_reasons(effects.iloc[position])],
                outside_training_range=outside,
                model=model.name,
            )
        )
    return responses


def snapshot_or_503(as_of: date) -> pd.DataFrame:
    """Load a snapshot, or answer 503 when the database is down."""
    try:
        return get_snapshot(as_of)
    except OperationalError as error:
        raise HTTPException(503, "The database is not reachable") from error


AsOf = Annotated[
    date,
    Query(
        description="Scoring date; only earlier orders are used",
        ge=date(2010, 6, 1),
        le=date(2011, 12, 10),
    ),
]
DEFAULT_AS_OF = date(2011, 12, 10)


@app.get("/health")
def health() -> dict[str, str]:
    """Report whether the model and the database are available."""
    model_ready = (get_settings().model_dir / "churn.joblib").exists()
    try:
        read_sql("SELECT 1 AS ok")
        database = "ok"
    except OperationalError:
        database = "unreachable"
    ready = model_ready and database == "ok"
    return {
        "status": "ok" if ready else "degraded",
        "model": "ok" if model_ready else "missing",
        "database": database,
    }


@app.get("/api/v1/model")
def model_info() -> dict:
    """Describe the served model and the season adjustment it applies."""
    model = get_model()
    return {
        "name": model.name,
        "trained_until": model.trained_until,
        "features": model.features,
        "churn_rate_in_training": round(model.train_rate, 4),
        "churn_rate_by_month": {k: round(v, 4) for k, v in sorted(model.monthly_rates.items())},
    }


@app.post("/api/v1/churn/predict")
def predict_churn(request: ChurnRequest) -> ChurnResponse:
    """Score one customer from features sent by the caller."""
    frame = pd.DataFrame([request.customer.model_dump()])[FEATURES].astype(float)
    return score(frame, request.month)[0]


@app.get("/api/v1/customers/{customer_id}/churn")
def customer_churn(
    customer_id: Annotated[str, Path(pattern=r"^\d{1,10}$")], as_of: AsOf = DEFAULT_AS_OF
) -> ChurnResponse:
    """Score a known customer from the warehouse."""
    snapshot = snapshot_or_503(as_of)
    if customer_id not in snapshot.index:
        raise HTTPException(
            404, f"Customer {customer_id} placed no order in the 180 days before {as_of}"
        )
    return score(snapshot.loc[[customer_id]], as_of.month)[0]


@app.post("/api/v1/campaign/plan")
def plan_campaign(request: CampaignRequest, as_of: AsOf = DEFAULT_AS_OF) -> CampaignResponse:
    """List the customers whose expected profit from an offer is positive."""
    snapshot = snapshot_or_503(as_of)
    probability = get_model().predict(snapshot, as_of.month)
    profit = pd.Series(
        customer_profit(
            probability, quarterly_value(snapshot), CampaignAssumptions(**request.model_dump())
        ),
        index=snapshot.index,
    )
    chosen = profit[profit > 0].sort_values(ascending=False)
    return CampaignResponse(
        active_customers=len(snapshot),
        contact=len(chosen),
        expected_profit=round(float(chosen.sum()), 2),
        profit_if_everyone_contacted=round(float(profit.sum()), 2),
        top_customers=[str(c) for c in chosen.index[:20]],
    )


@app.get("/api/v1/forecast")
def forecast(days: Annotated[int, Query(ge=1, le=28)] = 28) -> dict:
    """Return the stored daily order forecast with its 80% interval."""
    path = get_settings().report_dir / "forecast.csv"
    if not path.exists():
        raise HTTPException(503, "No forecast found. Run `commerceiq reports` first.")
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))[:days]
    points = [
        {
            "date": row["date"],
            **{k: float(row[k]) for k in ("forecast", "low_80", "high_80")},
        }
        for row in rows
    ]
    last = date.fromisoformat(points[-1]["date"])
    return {
        "from": points[0]["date"],
        "to": last.isoformat(),
        "data_until": (date.fromisoformat(points[0]["date"]) - timedelta(days=1)).isoformat(),
        "total_orders": round(sum(p["forecast"] for p in points), 1),
        "days": points,
    }
