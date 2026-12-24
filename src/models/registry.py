"""MLflow Experiment Tracking and Local Model Artifact Registry."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Optional
import joblib
import mlflow


REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ARTIFACT_DIR = REPO_ROOT / "models" / "artifacts"


def _resolve_path(path_like: str | Path) -> Path:
    p = Path(path_like)
    return p if p.is_absolute() else (REPO_ROOT / p)


def ensure_artifact_dir(artifact_dir: str | Path = DEFAULT_ARTIFACT_DIR) -> Path:
    path = _resolve_path(artifact_dir)
    path.mkdir(parents=True, exist_ok=True)
    return path


def save_model_artifacts(
    model: Any,
    benchmark_report: Dict[str, Any],
    fairness_report: Optional[Dict[str, Any]] = None,
    calibrated_model: Optional[Any] = None,
    artifact_dir: str = "models/artifacts",
) -> Path:
    """Persists the trained XGBoost model, calibrated wrapper, and JSON reports locally."""
    out_dir = ensure_artifact_dir(artifact_dir)

    joblib.dump(model, out_dir / "xgboost_ckd_model.joblib")
    if calibrated_model is not None:
        joblib.dump(calibrated_model, out_dir / "calibrated_ckd_model.joblib")

    with open(out_dir / "benchmark_report.json", "w", encoding="utf-8") as f:
        json.dump(benchmark_report, f, indent=2)

    if fairness_report is not None:
        with open(out_dir / "fairness_report.json", "w", encoding="utf-8") as f:
            json.dump(fairness_report, f, indent=2)

    return out_dir


_MODEL_CACHE: Dict[str, Any] = {}


def load_trained_model(
    model_path: str | Path = DEFAULT_ARTIFACT_DIR / "xgboost_ckd_model.joblib",
    use_cache: bool = True,
) -> Any:
    """Loads the persisted base XGBoost risk model (used for TreeSHAP & fallback)."""
    path = _resolve_path(model_path)
    cache_key = str(path)
    if use_cache and cache_key in _MODEL_CACHE:
        return _MODEL_CACHE[cache_key]
    if not path.exists():
        raise FileNotFoundError(f"Model artifact not found at {path}. Run xgboost_risk training first.")
    loaded = joblib.load(path)
    if use_cache:
        _MODEL_CACHE[cache_key] = loaded
    return loaded


def load_calibrated_model(
    model_path: str | Path = DEFAULT_ARTIFACT_DIR / "calibrated_ckd_model.joblib",
    use_cache: bool = True,
) -> Any:
    """Loads the calibrated probability model if present, falling back to base XGBoost."""
    path = _resolve_path(model_path)
    cache_key = str(path)
    if use_cache and cache_key in _MODEL_CACHE:
        return _MODEL_CACHE[cache_key]
    if path.exists():
        loaded = joblib.load(path)
        if use_cache:
            _MODEL_CACHE[cache_key] = loaded
        return loaded
    return load_trained_model(use_cache=use_cache)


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

    with mlflow.start_run(run_name="calibrated-xgboost-vs-4var-kfre") as run:
        mlflow.log_params(params)

        for k, v in xgb_metrics.items():
            if isinstance(v, (int, float)):
                mlflow.log_metric(f"xgb_{k}", float(v))

        for k, v in kfre_metrics.items():
            if isinstance(v, (int, float)):
                mlflow.log_metric(f"kfre_{k}", float(v))

        mlflow.log_metric("lift_roc_auc", float(xgb_metrics["roc_auc"] - kfre_metrics["roc_auc"]))
        mlflow.log_metric("lift_pr_auc", float(xgb_metrics["pr_auc"] - kfre_metrics["pr_auc"]))
        mlflow.log_metric("lift_early_stage_recall", float(xgb_metrics["early_stage_recall"] - kfre_metrics["early_stage_recall"]))

        art_path = Path(artifact_dir)
        if art_path.exists():
            mlflow.log_artifacts(str(art_path))

        run_id = run.info.run_id

    return run_id
