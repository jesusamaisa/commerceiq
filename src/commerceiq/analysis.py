"""Run the business questions in `sql/analysis` and write their answers to `reports/sql`."""

import re
import time
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from commerceiq.config import get_settings
from commerceiq.db import engine

HEADER = re.compile(r"^-- (question|concepts|note): (.+)$", re.MULTILINE)


@dataclass(frozen=True)
class Analysis:
    """One SQL file with the metadata from its header comment."""

    name: str
    path: Path
    question: str
    concepts: str
    sql: str


def load_analyses(folder: Path | None = None) -> list[Analysis]:
    """Read every analysis file, in numeric order."""
    folder = folder or get_settings().sql_dir / "analysis"
    analyses = []
    for path in sorted(folder.glob("*.sql")):
        sql = path.read_text(encoding="utf-8")
        header = dict(HEADER.findall(sql))
        missing = {"question", "concepts"} - header.keys()
        if missing:
            raise ValueError(f"{path.name} has no '{', '.join(sorted(missing))}' header line")
        analyses.append(Analysis(path.stem, path, header["question"], header["concepts"], sql))
    return analyses


def to_markdown(frame: pd.DataFrame, limit: int = 12) -> str:
    """Render the first rows of a result as a Markdown table."""
    shown = frame.head(limit).astype(object).where(frame.head(limit).notna(), "")
    lines = [
        "| " + " | ".join(map(str, shown.columns)) + " |",
        "|" + "---|" * len(shown.columns),
    ]
    lines += ["| " + " | ".join(map(str, row)) + " |" for row in shown.itertuples(index=False)]
    if len(frame) > limit:
        lines.append(f"\n*First {limit} of {len(frame)} rows.*")
    return "\n".join(lines)


def run_all() -> pd.DataFrame:
    """Run every analysis, save CSV files plus one Markdown summary, and return the timings."""
    out = get_settings().report_dir / "sql"
    out.mkdir(parents=True, exist_ok=True)
    sections, timings = ["# SQL analyses\n"], []
    eng = engine()
    with eng.connect() as conn:
        for item in load_analyses():
            started = time.perf_counter()
            # exec_driver_sql: the files contain ':' casts that text() would read as parameters.
            result = conn.exec_driver_sql(item.sql.replace("%", "%%"))
            frame = pd.DataFrame(result.fetchall(), columns=list(result.keys()))
            seconds = time.perf_counter() - started
            frame.to_csv(out / f"{item.name}.csv", index=False, lineterminator="\n")
            timings.append({"analysis": item.name, "rows": len(frame), "seconds": seconds})
            sections.append(
                f"## {item.name}\n\n**{item.question}**\n\n"
                f"Concepts: {item.concepts} · [query](../../sql/analysis/{item.path.name})\n\n"
                f"{to_markdown(frame)}\n"
            )
    eng.dispose()
    (out / "README.md").write_text("\n".join(sections), encoding="utf-8", newline="\n")
    return pd.DataFrame(timings)
