import pytest
from fastapi.testclient import TestClient

pytestmark = pytest.mark.db

CUSTOMER = {
    "recency_days": 20,
    "tenure_days": 300,
    "visits_total": 8,
    "visits_90d": 3,
    "visits_180d": 5,
    "spend_total": 2400.0,
    "spend_90d": 800.0,
    "spend_180d": 1500.0,
    "mean_visit_value": 300.0,
    "mean_gap_days": 40.0,
    "sd_gap_days": 15.0,
    "active_months": 7,
    "distinct_products": 60,
    "lines_per_order": 12.0,
    "is_uk": True,
    "cancellations_total": 1,
}


@pytest.fixture(scope="module")
def client(trained):
    from commerceiq import api

    api.get_model.cache_clear()
    api.get_snapshot.cache_clear()
    with TestClient(api.app) as test_client:
        yield test_client
    api.get_model.cache_clear()
    api.get_snapshot.cache_clear()


def predict(client, month=9, **changes):
    return client.post(
        "/api/v1/churn/predict", json={"month": month, "customer": CUSTOMER | changes}
    )


def test_health(client):
    assert client.get("/health").json() == {"status": "ok", "model": "ok", "database": "ok"}


def test_prediction_has_reasons(client):
    body = predict(client).json()
    assert 0 < body["churn_probability"] < 1
    assert len(body["reasons"]) == 3


def test_one_time_buyer_without_gaps_is_accepted(client):
    changes = {
        "visits_total": 1, "visits_90d": 1, "visits_180d": 1, "active_months": 1,
        "tenure_days": 20, "mean_gap_days": None, "sd_gap_days": None,
    }  # fmt: skip
    assert predict(client, **changes).status_code == 200


def test_extreme_values_are_flagged(client):
    body = predict(client, spend_total=5e7, spend_180d=4e7).json()
    assert {"spend_total", "spend_180d"} <= set(body["outside_training_range"])


@pytest.mark.parametrize(
    "changes",
    [
        {"recency_days": 200},  # outside the population the model was trained on
        {"visits_90d": 9},
        {"recency_days": 150, "tenure_days": 100},
        {"visits_90d": 0},
        {"spend_total": -1},
    ],
)
def test_contradictory_customers_are_rejected(client, changes):
    assert predict(client, **changes).status_code == 422


def test_invalid_month_is_rejected(client):
    assert predict(client, month=13).status_code == 422


def test_known_customer(client):
    from commerceiq.churn import TEST_CUTOFF, load_snapshot

    known = load_snapshot(TEST_CUTOFF)["customer_id"].iloc[0]
    response = client.get(f"/api/v1/customers/{known}/churn", params={"as_of": "2011-09-01"})
    assert response.status_code == 200


def test_unknown_customer_and_bad_id(client):
    assert client.get("/api/v1/customers/99999/churn").status_code == 404
    assert client.get("/api/v1/customers/abc/churn").status_code == 422
    assert (
        client.get("/api/v1/customers/1/churn", params={"as_of": "2030-01-01"}).status_code == 422
    )


def test_campaign_only_contacts_profitable_customers(client):
    plan = client.post("/api/v1/campaign/plan", json={"save_rate": 0.3, "discount": 0.05}).json()
    assert plan["contact"] <= plan["active_customers"]
    assert plan["expected_profit"] >= max(0, plan["profit_if_everyone_contacted"])
    hopeless = client.post("/api/v1/campaign/plan", json={"save_rate": 0.0}).json()
    assert hopeless["contact"] == 0
