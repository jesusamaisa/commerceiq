"""Small helpers around psycopg and pandas."""

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import pandas as pd
import psycopg
from sqlalchemy import Engine, create_engine, text

from commerceiq.config import get_settings


@contextmanager
def connect() -> Iterator[psycopg.Connection]:
    """Open a connection that commits on success and rolls back on error."""
    with psycopg.connect(get_settings().dsn, connect_timeout=10) as conn:
        yield conn


def engine() -> Engine:
    """Return a SQLAlchemy engine for pandas reads and writes."""
    return create_engine(get_settings().sqlalchemy_url)


def read_sql(query: str, params: dict | None = None) -> pd.DataFrame:
    """Run a query and return the result as a DataFrame."""
    eng = engine()
    try:
        with eng.connect() as conn:
            return pd.read_sql(text(query), conn, params=params)
    finally:
        eng.dispose()


def run_script(path: Path) -> None:
    """Execute a multi-statement SQL file in one transaction."""
    with connect() as conn:
        conn.execute(path.read_text(encoding="utf-8"))
