"""Shared fixtures. Database tests run in their own database, never in the real warehouse."""

import os

import psycopg
import pytest

TEST_DB = "commerceiq_test"


@pytest.fixture(scope="session")
def warehouse(tmp_path_factory):
    """Build the full warehouse from synthetic files in a throwaway database."""
    from commerceiq import cli
    from commerceiq.config import Settings, get_settings
    from commerceiq.ingest import load_all
    from commerceiq.synthetic import write_dataset

    admin = Settings()
    try:
        with psycopg.connect(admin.dsn, autocommit=True) as conn:
            conn.execute(f"DROP DATABASE IF EXISTS {TEST_DB} WITH (FORCE)")
            conn.execute(f"CREATE DATABASE {TEST_DB}")
    except psycopg.OperationalError:
        if os.environ.get("CI"):
            raise
        pytest.skip("PostgreSQL is not running (docker compose up -d db)")

    folder = tmp_path_factory.mktemp("commerceiq")
    overrides = {
        "POSTGRES_DB": TEST_DB,
        "MODEL_DIR": str(folder / "models"),
        "REPORT_DIR": str(folder / "reports"),
    }
    previous = {name: os.environ.get(name) for name in overrides}
    os.environ.update(overrides)
    get_settings.cache_clear()
    write_dataset(folder / "raw")
    counts = load_all(folder / "raw")
    cli.transform()
    yield counts
    for name, value in previous.items():
        os.environ.pop(name) if value is None else os.environ.update({name: value})
    get_settings.cache_clear()


@pytest.fixture(scope="session")
def trained(warehouse):
    """Train the churn model on the synthetic warehouse."""
    from commerceiq.churn import train_and_evaluate

    return train_and_evaluate()
