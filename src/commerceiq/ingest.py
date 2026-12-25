"""Load the source files into the `raw` schema with COPY.

Loading is a full refresh: the raw tables are dropped and rebuilt, so running it twice
gives the same result as running it once.
"""

import csv
import io
import logging
from pathlib import Path

import pandas as pd
import psycopg

from commerceiq.config import get_settings
from commerceiq.db import connect, run_script

log = logging.getLogger(__name__)

OLIST_FILES = {
    "customers": "olist_customers_dataset.csv",
    "orders": "olist_orders_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "order_payments": "olist_order_payments_dataset.csv",
    "order_reviews": "olist_order_reviews_dataset.csv",
    "products": "olist_products_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "geolocation": "olist_geolocation_dataset.csv",
    "category_translation": "product_category_name_translation.csv",
}

RETAIL_COLUMNS = [
    "invoice",
    "stock_code",
    "description",
    "quantity",
    "invoice_date",
    "price",
    "customer_id",
    "country",
    "source_sheet",
]


def read_header(path: Path) -> list[str]:
    """Return the column names of a CSV file, without a byte-order mark."""
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return next(csv.reader(handle))


def copy_csv(conn: psycopg.Connection, table: str, path: Path) -> int:
    """Stream one CSV file into `raw.<table>` and return the number of loaded rows."""
    columns = ", ".join(read_header(path))
    statement = (
        f"COPY raw.{table} ({columns}) FROM STDIN "
        f"WITH (FORMAT csv, HEADER true, FORCE_NULL ({columns}))"
    )
    with (
        conn.cursor() as cur,
        path.open(encoding="utf-8-sig", newline="") as handle,
        cur.copy(statement) as copy,
    ):
        while chunk := handle.read(1 << 20):
            copy.write(chunk)
    return conn.execute(f"SELECT count(*) FROM raw.{table}").fetchone()[0]


def read_online_retail(folder: Path) -> pd.DataFrame:
    """Read Online Retail II from the published workbook, or from a CSV with a `Sheet` column."""
    text_columns = {"Invoice": str, "StockCode": str, "Customer ID": str}
    csv_path = folder / "online_retail_II.csv"
    if csv_path.exists():
        frame = pd.read_csv(csv_path, dtype=text_columns, parse_dates=["InvoiceDate"])
    else:
        sheets = pd.read_excel(
            folder / "online_retail_II.xlsx",
            sheet_name=None,
            engine="calamine",
            dtype={"Invoice": str, "StockCode": str},
        )
        numbered = (sheet.assign(Sheet=i) for i, sheet in enumerate(sheets.values(), start=1))
        frame = pd.concat(numbered, ignore_index=True)
    frame.columns = RETAIL_COLUMNS
    # Excel stores the identifier as a float (13085.0); keep it as text without the decimals.
    numeric_id = pd.to_numeric(frame["customer_id"], errors="coerce").astype("Int64")
    frame["customer_id"] = numeric_id.astype("string")
    return frame


def copy_frame(conn: psycopg.Connection, table: str, frame: pd.DataFrame) -> int:
    """Load a DataFrame into `raw.<table>` with COPY and return the number of loaded rows."""
    buffer = io.StringIO()
    frame.to_csv(buffer, index=False, header=False)
    buffer.seek(0)
    columns = ", ".join(frame.columns)
    with (
        conn.cursor() as cur,
        cur.copy(f"COPY raw.{table} ({columns}) FROM STDIN WITH (FORMAT csv)") as copy,
    ):
        while chunk := buffer.read(1 << 20):
            copy.write(chunk)
    return conn.execute(f"SELECT count(*) FROM raw.{table}").fetchone()[0]


def load_all(raw_dir: Path | None = None) -> dict[str, int]:
    """Rebuild the raw schema from `raw_dir` and return row counts per table."""
    settings = get_settings()
    raw_dir = raw_dir or settings.data_dir / "raw"
    run_script(settings.sql_dir / "ddl" / "001_raw_tables.sql")
    counts: dict[str, int] = {}
    with connect() as conn:
        for table, file_name in OLIST_FILES.items():
            counts[table] = copy_csv(conn, table, raw_dir / "olist" / file_name)
            log.info("raw.%s: %d rows", table, counts[table])
        retail = read_online_retail(raw_dir / "online_retail_ii")
        counts["online_retail"] = copy_frame(conn, "online_retail", retail)
        log.info("raw.online_retail: %d rows", counts["online_retail"])
        conn.execute("ANALYZE")
    return counts
