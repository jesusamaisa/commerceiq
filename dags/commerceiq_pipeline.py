"""Rebuild the warehouse, the model and the reports once a month."""

from datetime import datetime, timedelta

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

COMMAND = "cd /opt/commerceiq && .venv/bin/commerceiq"

with DAG(
    dag_id="commerceiq_pipeline",
    schedule="@monthly",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,  # every step rewrites the same tables
    default_args={"retries": 1, "retry_delay": timedelta(minutes=2)},
    tags=["commerceiq"],
) as dag:
    ingest, transform, analyze, train, reports = (
        BashOperator(task_id=step, bash_command=f"{COMMAND} {step}")
        for step in ("ingest", "transform", "analyze", "train", "reports")
    )
    # A failed dbt data test stops the run here, so no model is trained on bad data.
    ingest >> transform >> [analyze, train] >> reports
