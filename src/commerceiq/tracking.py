"""Record training runs in a local MLflow database."""

import os

os.environ.setdefault("MLFLOW_DISABLE_AGENT_HINT", "1")

import mlflow  # noqa: E402

from commerceiq.config import get_settings  # noqa: E402


def log_churn_run(report: dict) -> str:
    """Store one training run: parameters, metrics, the report and the model file."""
    settings = get_settings()
    mlflow.set_tracking_uri(settings.mlflow_uri)
    mlflow.set_experiment("churn")
    best = report["selected_model"]
    validation = next(row for row in report["validation"] if row["model"] == best)
    test = next(row for row in report["test"] if row["model"] == f"{best} + seasonal shift")
    with mlflow.start_run(run_name=best) as run:
        mlflow.log_params(
            {
                "model": best,
                "test_cutoff": report["test_cutoff"],
                "train_rows": report["train_rows"],
                "candidates": len(report["validation"]),
            }
        )
        mlflow.log_metrics({f"val_{k}": v for k, v in validation.items() if k != "model"})
        mlflow.log_metrics({f"test_{k}": v for k, v in test.items() if k != "model"})
        mlflow.log_artifact(str(settings.report_dir / "churn_metrics.json"))
        mlflow.log_artifact(str(settings.model_dir / "churn.joblib"))
        return run.info.run_id
