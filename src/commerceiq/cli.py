"""Command line entry points. `commerceiq run-all` rebuilds everything from the raw files."""

import json
import logging
import os
import subprocess
import sys
from pathlib import Path
from typing import Annotated

import typer

from commerceiq.config import ROOT, get_settings

app = typer.Typer(no_args_is_help=True, add_completion=False)
RawDir = Annotated[Path | None, typer.Option(help="Folder with olist/ and online_retail_ii/")]


@app.callback()
def main() -> None:
    """Configure logging for every command."""
    logging.basicConfig(
        level="INFO", format="%(asctime)s %(name)s: %(message)s", datefmt="%H:%M:%S"
    )


@app.command()
def synthetic(folder: Path) -> None:
    """Write a small made-up dataset with the same files and quirks as the real one."""
    from commerceiq.synthetic import write_dataset

    write_dataset(folder)


@app.command()
def ingest(raw_dir: RawDir = None) -> None:
    """Load the source files into the raw schema."""
    from commerceiq.ingest import load_all

    load_all(raw_dir)


@app.command()
def transform() -> None:
    """Build the warehouse with dbt and run its data tests."""
    settings = get_settings()
    env = os.environ | {
        "POSTGRES_HOST": settings.postgres_host,
        "POSTGRES_PORT": str(settings.postgres_port),
        "POSTGRES_DB": settings.postgres_db,
        "POSTGRES_USER": settings.postgres_user,
        "POSTGRES_PASSWORD": settings.postgres_password,
    }
    folder = str(ROOT / "dbt")
    code = "from dbt.cli.main import cli; cli()"
    command = [
        sys.executable,
        "-c",
        code,
        "build",
        "--project-dir",
        folder,
        "--profiles-dir",
        folder,
    ]
    if subprocess.run(command, env=env, check=False).returncode != 0:
        raise typer.Exit(1)


@app.command()
def analyze() -> None:
    """Answer every business question in sql/analysis."""
    from commerceiq.analysis import run_all

    timings = run_all()
    typer.echo(f"{len(timings)} analyses in {timings['seconds'].sum():.1f} s")


@app.command()
def train(track: Annotated[bool, typer.Option(help="Log the run to MLflow")] = True) -> None:
    """Select, test and save the churn model."""
    from commerceiq.churn import train_and_evaluate

    report = train_and_evaluate()
    if track:
        from commerceiq.tracking import log_churn_run

        typer.echo(f"MLflow run {log_churn_run(report)}")
    typer.echo(json.dumps(report["test"], indent=2))


@app.command()
def reports() -> None:
    """Run the remaining studies. Needs a trained model."""
    from commerceiq import (
        campaign,
        clv_report,
        delivery,
        experiment_report,
        figures,
        forecast,
        segmentation,
    )

    for study in (campaign, segmentation, clv_report, delivery, forecast, experiment_report):
        study.run()
        typer.echo(f"{study.__name__} done")
    figures.draw_all()


@app.command()
def benchmark() -> None:
    """Time the optimised queries against their first versions."""
    from commerceiq.benchmark import run_benchmark

    for name, value in run_benchmark().items():
        typer.echo(f"{name:34s}{value:10.2f}")


@app.command()
def run_all(raw_dir: RawDir = None) -> None:
    """Run the whole pipeline: ingest, transform, analyze, train, reports."""
    ingest(raw_dir)
    transform()
    analyze()
    train()
    reports()
