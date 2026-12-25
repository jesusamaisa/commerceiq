"""End-to-end checks on the synthetic warehouse."""

import pytest

from commerceiq.churn import FEATURES, TEST_CUTOFF, load_snapshot
from commerceiq.db import connect, read_sql

pytestmark = pytest.mark.db


def scalar(query: str):
    return read_sql(query).iloc[0, 0]


def test_ingest_loads_every_row(warehouse):
    assert warehouse["orders"] == 6000
    assert warehouse["order_reviews"] == 6020


def test_multiline_review_text_survives(warehouse):
    assert scalar(
        "SELECT count(*) FROM raw.order_reviews WHERE review_comment_message LIKE '%\nobrigado'"
    )


def test_overlapping_sheets_are_counted_once(warehouse):
    raw = scalar("SELECT count(*) FROM raw.online_retail WHERE invoice_date::date = '2010-12-05'")
    staged = scalar(
        "SELECT count(*) FROM staging.stg_retail_lines WHERE invoiced_at::date = '2010-12-05'"
    )
    assert raw == 2 * staged > 0


def test_latest_review_wins(warehouse):
    assert scalar("SELECT count(*) FROM marketplace.fact_reviews") == 6000
    assert (
        scalar("SELECT review_id FROM marketplace.fact_reviews WHERE order_id = 'o00000'")
        == "x00000"
    )


def test_non_sales_do_not_reach_revenue(warehouse):
    invoices = "('480001', '480002', 'A480003')"
    assert scalar(f"SELECT count(*) FROM retail.fact_orders WHERE invoice IN {invoices}") == 0


def test_features_ignore_cancellations_that_happen_after_the_cutoff(warehouse):
    """Leakage guard: rewriting the future must leave features untouched."""
    before = load_snapshot(TEST_CUTOFF).set_index("customer_id")[FEATURES]
    with connect() as conn:
        conn.execute(
            "UPDATE retail.fact_lines SET is_reversed = true, "
            "reversed_at = TIMESTAMP '2011-12-01' "
            "WHERE line_type = 'sale' AND NOT is_reversed AND invoiced_at < '2011-09-01'"
        )
        conn.commit()
        try:
            after = load_snapshot(TEST_CUTOFF).set_index("customer_id")[FEATURES]
        finally:
            conn.execute(
                "UPDATE retail.fact_lines SET is_reversed = false, reversed_at = NULL "
                "WHERE reversed_at = TIMESTAMP '2011-12-01'"
            )
    assert before.equals(after)


def test_all_analyses_run(warehouse):
    from commerceiq.analysis import run_all

    assert len(run_all()) == 48


def test_training_report_is_complete(trained):
    assert trained["selected_model"] not in ("recency_rule", "bg_nbd")
    scores = {row["model"]: row["roc_auc"] for row in trained["test"]}
    assert scores[trained["selected_model"]] > 0.55


def test_studies_and_figures_run(trained):
    from commerceiq.cli import reports
    from commerceiq.config import get_settings

    reports()
    folder = get_settings().report_dir
    assert len(list((folder / "figures").glob("*.png"))) == 7
    assert (folder / "forecast.csv").exists()
