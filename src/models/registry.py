"""MLflow Experiment Tracking and Local Model Artifact Registry."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Optional
import joblib
import mlflow


def ensure_artifact_dir(artifact_dir: str = "models/artifacts") -> Path:
    path = Path(artifact_dir)
    path.mkdir(parents=True, exist_ok=True)
    return path


def save_model_artifacts(
    model: Any,
    benchmark_report: Dict[str, Any],
    fairness_report: Optional[Dict[str, Any]] = None,
    artifact_dir: str = "models/artifacts",
) -> Path:
    """Persists the trained XGBoost model and JSON benchmark/fairness reports locally."""
    out_dir = ensure_artifact_dir(artifact_dir)

    model_path = out_dir / "xgboost_ckd_model.joblib"
    joblib.dump(model, model_path)

    report_path = out_dir / "benchmark_report.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(benchmark_report, f, indent=2)

    if fairness_report is not None:
        fairness_path = out_dir / "fairness_report.json"
        with open(fairness_path, "w", encoding="utf-8") as f:
            json.dump(fairness_report, f, indent=2)

    return out_dir


def load_trained_model(model_path: str = "models/artifacts/xgboost_ckd_model.joblib") -> Any:
    """Loads a persisted XGBoost risk model."""
    path = Path(model_path)
    if not path.exists():
        raise FileNotFoundError(f"Model artifact not found at {path}. Run xgboost_risk training first.")
    return joblib.load(path)


def log_mlflow_benchmark(
    model: Any,
    params: Dict[str, Any],
    xgb_metrics: Dict[str, float],
    kfre_metrics: Dict[str, float],
    artifact_dir: str = "models/artifacts",
    experiment_name: str = "nephropulse-ckd-early-warning",
    tracking_uri: str = "sqlite:///mlflow.db",
) -> str:
    """Logs parameters, benchmark metrics (XGBoost vs KFRE), and artifacts to MLflow."""
    mlflow.set_tracking_uri(tracking_uri)
    mlflow.set_experiment(experiment_name)

    with mlflow.start_run(run_name="xgboost-vs-4var-kfre") as run:
        mlflow.log_params(params)

        # Log XGBoost metrics
        for k, v in xgb_metrics.items():
            if isinstance(v, (int, float)):
                mlflow.log_metric(f"xgb_{k}", float(v))

        # Log KFRE baseline metrics on the exact same holdout split
        for k, v in kfre_metrics.items():
            if isinstance(v, (int, float)):
                mlflow.log_metric(f"kfre_{k}", float(v))

        # Log relative lifts
        mlflow.log_metric("lift_roc_auc", float(xgb_metrics["roc_auc"] - kfre_metrics["roc_auc"]))
        mlflow.log_metric("lift_pr_auc", float(xgb_metrics["pr_auc"] - kfre_metrics["pr_auc"]))
        mlflow.log_metric("lift_early_stage_recall", float(xgb_metrics["early_stage_recall"] - kfre_metrics["early_stage_recall"]))

        # Log local artifact directory
        art_path = Path(artifact_dir)
        if art_path.exists():
            mlflow.log_artifacts(str(art_path))

        run_id = run.info.run_id

    return run_id
