"""Measure the query optimisations described in `docs/query-optimization.md`."""

import statistics
import time
from collections.abc import Callable

import psycopg

from commerceiq.config import get_settings


def _median_ms(run: Callable[[], object], repeats: int) -> float:
    """Return the median wall-clock time of `run` in milliseconds."""
    durations = []
    for _ in range(repeats):
        started = time.perf_counter()
        run()
        durations.append((time.perf_counter() - started) * 1000)
    return statistics.median(durations)


def run_benchmark() -> dict[str, float]:
    """Time each query before and after its optimisation. Raises if the results differ."""
    sql_dir = get_settings().sql_dir
    slow = (sql_dir / "optimization/02_basket_pairs_before.sql").read_text(encoding="utf-8")
    fast = (sql_dir / "analysis/44_products_bought_together.sql").read_text(encoding="utf-8")
    history = (sql_dir / "optimization/03_customer_history.sql").read_text(encoding="utf-8")
    results: dict[str, float] = {}
    with psycopg.connect(get_settings().dsn, autocommit=True) as conn:
        if set(conn.execute(slow).fetchall()) != set(conn.execute(fast).fetchall()):
            raise AssertionError("The optimised basket query returns different rows")
        results["pairs_names_joined_first_ms"] = _median_ms(lambda: conn.execute(slow), 1)
        results["pairs_counted_first_ms"] = _median_ms(lambda: conn.execute(fast), 2)
        conn.execute("SET work_mem = '256MB'")
        results["pairs_counted_first_256mb_ms"] = _median_ms(lambda: conn.execute(fast), 2)
        conn.execute("RESET work_mem")

        params = {
            "customer_id": conn.execute(
                "SELECT customer_unique_id FROM marketplace.dim_customers "
                "ORDER BY order_count DESC LIMIT 1"
            ).fetchone()[0]
        }

        # prepare=False: a prepared statement would keep its index plan after the SET below,
        # and the "sequential scan" timing would silently measure the index again.
        def lookup() -> None:
            conn.execute(history, params, prepare=False)

        lookup()
        results["history_with_index_ms"] = _median_ms(lookup, 50)
        for option in ("enable_indexscan", "enable_bitmapscan"):
            conn.execute(f"SET {option} = off")
        results["history_sequential_scan_ms"] = _median_ms(lookup, 50)
    return results
