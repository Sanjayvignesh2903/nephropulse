"""XGBoost Early-Warning Risk Model, Probability Calibration & KFRE Benchmark Engine.

Trains a regularized XGBoost classifier + Sigmoid probability calibrator on leak-free
longitudinal features (visits 1 .. N-1) to predict rapid CKD progression, benchmarks
head-to-head against the clinical 4-variable KFRE baseline on the exact same stratified
holdout split, runs fairness checks, and logs runs to MLflow.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import numpy as np
import pandas as pd
import yaml
from sklearn.calibration import CalibratedClassifierCV
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedKFold, train_test_split
from xgboost import XGBClassifier

from src.models.feature_pipeline import get_feature_columns
from src.models.registry import log_mlflow_benchmark, save_model_artifacts


def load_model_config(config_path: str = "config/model_config.yaml") -> Dict[str, Any]:
    path = Path(config_path)
    if not path.exists():
        return {
            "experiment": {"name": "nephropulse-ckd-early-warning", "tracking_uri": "sqlite:///mlflow.db", "artifact_dir": "models/artifacts"},
            "data": {"features_path": "data/processed/patient_features.parquet", "target_column": "target_rapid_progressor", "test_size": 0.20, "cv_folds": 5, "random_state": 42},
            "xgboost": {"n_estimators": 180, "max_depth": 4, "learning_rate": 0.05, "subsample": 0.85, "colsample_bytree": 0.85, "min_child_weight": 3, "reg_alpha": 0.5, "reg_lambda": 1.5, "eval_metric": "aucpr", "random_state": 42},
            "calibration": {"enabled": True, "method": "sigmoid", "cv_folds": 5},
            "thresholds": {"high_risk_prob": 0.20, "kfre_5yr_referral_cutoff": 0.03},
        }
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def evaluate_predictions(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    is_early_stage: np.ndarray,
    threshold: float = 0.20,
) -> Dict[str, float]:
    """Computes clinical & ML discrimination, calibration, and early-stage recall."""
    y_pred = (y_prob >= threshold).astype(int)

    roc_auc = float(roc_auc_score(y_true, y_prob)) if len(np.unique(y_true)) > 1 else 0.0
    pr_auc = float(average_precision_score(y_true, y_prob)) if len(np.unique(y_true)) > 1 else 0.0
    brier = float(brier_score_loss(y_true, y_prob))
    rec = float(recall_score(y_true, y_pred, zero_division=0))
    prec = float(precision_score(y_true, y_pred, zero_division=0))
    f1 = float(f1_score(y_true, y_pred, zero_division=0))

    early_mask = (is_early_stage == 1) & (y_true == 1)
    early_recall = float((y_pred[early_mask] == 1).mean()) if early_mask.sum() > 0 else 0.0

    return {
        "roc_auc": round(roc_auc, 4),
        "pr_auc": round(pr_auc, 4),
        "brier_score": round(brier, 4),
        "recall": round(rec, 4),
        "precision": round(prec, 4),
        "f1": round(f1, 4),
        "early_stage_recall": round(early_recall, 4),
    }


def train_and_benchmark(
    features_df: Optional[pd.DataFrame] = None,
    config_path: str = "config/model_config.yaml",
    log_to_mlflow: bool = True,
) -> Tuple[XGBClassifier, Dict[str, Any], pd.DataFrame]:
    """Trains base + calibrated XGBoost risk model, runs 5-fold CV, and benchmarks vs 4-var KFRE."""
    cfg = load_model_config(config_path)
    data_cfg = cfg["data"]
    xgb_cfg = dict(cfg["xgboost"])
    cal_cfg = cfg.get("calibration", {"enabled": True, "method": "sigmoid", "cv_folds": 5})
    exp_cfg = cfg["experiment"]
    thresh_cfg = cfg["thresholds"]

    if features_df is None:
        features_df = pd.read_parquet(data_cfg["features_path"])

    feature_cols = get_feature_columns()
    target_col = data_cfg["target_column"]
    seed = int(data_cfg["random_state"])

    X = features_df[feature_cols].astype(float)
    y = features_df[target_col].astype(int).to_numpy()

    idx = np.arange(len(features_df))
    train_idx, test_idx = train_test_split(
        idx,
        test_size=float(data_cfg["test_size"]),
        stratify=y,
        random_state=seed,
    )

    X_train, y_train = X.iloc[train_idx], y[train_idx]
    X_test, y_test = X.iloc[test_idx], y[test_idx]
    test_meta = features_df.iloc[test_idx].copy().reset_index(drop=True)

    n_pos = max(int(y_train.sum()), 1)
    n_neg = max(int((y_train == 0).sum()), 1)
    scale_pos_weight = round(n_neg / n_pos, 3)

    skf = StratifiedKFold(n_splits=int(data_cfg["cv_folds"]), shuffle=True, random_state=seed)
    cv_roc_scores: List[float] = []
    cv_pr_scores: List[float] = []

    for tr_i, val_i in skf.split(X_train, y_train):
        fold_model = XGBClassifier(**xgb_cfg, scale_pos_weight=scale_pos_weight)
        fold_model.fit(X_train.iloc[tr_i], y_train[tr_i], verbose=False)
        val_prob = fold_model.predict_proba(X_train.iloc[val_i])[:, 1]
        cv_roc_scores.append(roc_auc_score(y_train[val_i], val_prob))
        cv_pr_scores.append(average_precision_score(y_train[val_i], val_prob))

    # Base XGBoost model (used for TreeSHAP)
    final_model = XGBClassifier(**xgb_cfg, scale_pos_weight=scale_pos_weight)
    final_model.fit(X_train, y_train, verbose=False)

    # Sigmoid / Platt Probability Calibrator (fixes probability calibration & reduces subgroup gap)
    calibrated_model = None
    if cal_cfg.get("enabled", True):
        cal_base = XGBClassifier(**xgb_cfg, scale_pos_weight=scale_pos_weight)
        calibrated_model = CalibratedClassifierCV(
            cal_base,
            method=str(cal_cfg.get("method", "sigmoid")),
            cv=int(cal_cfg.get("cv_folds", 5)),
        )
        calibrated_model.fit(X_train, y_train)
        xgb_test_prob = calibrated_model.predict_proba(X_test)[:, 1]
    else:
        xgb_test_prob = final_model.predict_proba(X_test)[:, 1]

    kfre_test_prob = test_meta["kfre_5yr_prob"].to_numpy()
    is_early_stage = test_meta["latest_g_stage"].isin(["G1", "G2"]).astype(int).to_numpy()

    high_thresh = float(thresh_cfg["high_risk_prob"])
    xgb_metrics = evaluate_predictions(
        y_true=y_test,
        y_prob=xgb_test_prob,
        is_early_stage=is_early_stage,
        threshold=high_thresh,
    )
    kfre_metrics = evaluate_predictions(
        y_true=y_test,
        y_prob=kfre_test_prob,
        is_early_stage=is_early_stage,
        threshold=float(thresh_cfg["kfre_5yr_referral_cutoff"]),
    )

    test_meta["xgb_risk_prob"] = np.round(xgb_test_prob, 4)

    benchmark_report: Dict[str, Any] = {
        "cohort_size": int(len(features_df)),
        "train_size": int(len(X_train)),
        "test_size": int(len(X_test)),
        "positive_prevalence": round(float(y.mean()), 4),
        "calibration_method": str(cal_cfg.get("method", "none")) if cal_cfg.get("enabled", True) else "none",
        "screening_threshold": high_thresh,
        "cv_5fold_roc_auc_mean": round(float(np.mean(cv_roc_scores)), 4),
        "cv_5fold_roc_auc_std": round(float(np.std(cv_roc_scores)), 4),
        "cv_5fold_pr_auc_mean": round(float(np.mean(cv_pr_scores)), 4),
        "cv_5fold_pr_auc_std": round(float(np.std(cv_pr_scores)), 4),
        "xgboost_holdout": xgb_metrics,
        "kfre_4var_holdout": kfre_metrics,
        "lift_over_kfre": {
            "roc_auc": round(xgb_metrics["roc_auc"] - kfre_metrics["roc_auc"], 4),
            "pr_auc": round(xgb_metrics["pr_auc"] - kfre_metrics["pr_auc"], 4),
            "early_stage_recall": round(xgb_metrics["early_stage_recall"] - kfre_metrics["early_stage_recall"], 4),
        },
        "feature_count": len(feature_cols),
    }

    from src.models.explainability import compute_global_feature_importance, run_fairness_audit

    fairness_report = run_fairness_audit(
        df_meta=test_meta,
        y_true=y_test,
        y_prob=xgb_test_prob,
        threshold=high_thresh,
    )
    global_shap = compute_global_feature_importance(final_model, X_test, feature_cols, top_k=10)
    benchmark_report["top_global_shap_features"] = global_shap

    art_dir = save_model_artifacts(
        model=final_model,
        calibrated_model=calibrated_model,
        benchmark_report=benchmark_report,
        fairness_report=fairness_report,
        artifact_dir=exp_cfg["artifact_dir"],
    )

    if log_to_mlflow:
        params_to_log = {
            **xgb_cfg,
            "scale_pos_weight": scale_pos_weight,
            "n_features": len(feature_cols),
            "calibration": benchmark_report["calibration_method"],
            "screening_threshold": high_thresh,
        }
        run_id = log_mlflow_benchmark(
            model=final_model,
            params=params_to_log,
            xgb_metrics=xgb_metrics,
            kfre_metrics=kfre_metrics,
            artifact_dir=str(art_dir),
            experiment_name=exp_cfg["name"],
            tracking_uri=exp_cfg["tracking_uri"],
        )
        benchmark_report["mlflow_run_id"] = run_id

    return final_model, benchmark_report, test_meta


if __name__ == "__main__":
    model, report, test_df = train_and_benchmark(log_to_mlflow=True)
    print("\n=== NephroPulse Sprint 3 Benchmark: Calibrated XGBoost vs 4-Var KFRE ===")
    print(f"5-Fold CV ROC-AUC: {report['cv_5fold_roc_auc_mean']:.4f} +/- {report['cv_5fold_roc_auc_std']:.4f}")
    print(f"5-Fold CV PR-AUC : {report['cv_5fold_pr_auc_mean']:.4f} +/- {report['cv_5fold_pr_auc_std']:.4f}")
    print("\nHoldout Comparison:")
    print(f"  4-Var KFRE         -> ROC-AUC: {report['kfre_4var_holdout']['roc_auc']:.4f} | PR-AUC: {report['kfre_4var_holdout']['pr_auc']:.4f} | Early Stage (G1/G2) Recall: {report['kfre_4var_holdout']['early_stage_recall']:.4f}")
    print(f"  Calibrated XGBoost -> ROC-AUC: {report['xgboost_holdout']['roc_auc']:.4f} | PR-AUC: {report['xgboost_holdout']['pr_auc']:.4f} | Early Stage (G1/G2) Recall: {report['xgboost_holdout']['early_stage_recall']:.4f}")
    print(f"  MLflow Run ID: {report.get('mlflow_run_id')}")
