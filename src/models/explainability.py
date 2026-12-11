"""SHAP Explainability & Demographic Fairness Audit for NephroPulse.

Provides:
1. Local patient-level TreeSHAP explanations (top risk drivers & protective factors)
   formatted for the FastAPI / React Nurse HIL Workbench.
2. Global feature attribution rankings across the cohort.
3. Subgroup fairness audit across Sex (Female vs Male) and Age brackets (<50, 50-65, >65)
   measuring Equal Opportunity (TPR/Recall gap) and Demographic Parity.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple
import numpy as np
import pandas as pd
import xgboost as xgb
from pydantic import BaseModel, Field
from sklearn.metrics import recall_score, roc_auc_score


class FeatureContribution(BaseModel):
    """Single feature attribution from TreeSHAP."""
    feature: str
    feature_value: float
    shap_value: float
    direction: str = Field(..., description="'RISK_INCREASING' or 'PROTECTIVE'")


class PatientShapExplanation(BaseModel):
    """Structured local SHAP waterfall payload for Nurse HIL Dashboard."""
    patient_id: Optional[str] = None
    base_value_logit: float
    predicted_risk_prob: float
    top_risk_drivers: List[FeatureContribution]
    top_protective_drivers: List[FeatureContribution]


def _compute_shap_matrix(model: xgb.XGBClassifier, X: pd.DataFrame) -> Tuple[np.ndarray, float]:
    """Computes exact TreeSHAP matrix using shap.TreeExplainer with native XGBoost fallback."""
    try:
        import shap
        explainer = shap.TreeExplainer(model)
        shap_vals = explainer.shap_values(X)
        if isinstance(shap_vals, list):
            shap_vals = shap_vals[1]
        base_val = explainer.expected_value
        if isinstance(base_val, (list, np.ndarray)):
            base_val = float(np.ravel(base_val)[-1])
        return np.asarray(shap_vals, dtype=float), float(base_val)
    except Exception:
        # Exact TreeSHAP via native XGBoost booster pred_contribs (last column is bias/base value)
        booster = model.get_booster()
        dmat = xgb.DMatrix(X, feature_names=list(X.columns))
        contribs = booster.predict(dmat, pred_contribs=True)
        return contribs[:, :-1], float(contribs[0, -1])


def explain_patient(
    model: xgb.XGBClassifier,
    patient_features: pd.DataFrame,
    feature_names: List[str],
    patient_id: Optional[str] = None,
    top_k: int = 5,
) -> PatientShapExplanation:
    """Generates a structured local SHAP explanation for a single patient row."""
    if len(patient_features) != 1:
        raise ValueError(f"explain_patient expects exactly 1 row, got {len(patient_features)}")

    X_row = patient_features[feature_names].astype(float)
    shap_matrix, base_val = _compute_shap_matrix(model, X_row)
    row_shap = shap_matrix[0]
    row_vals = X_row.iloc[0].to_numpy(dtype=float)
    pred_prob = float(model.predict_proba(X_row)[0, 1])

    contribs: List[FeatureContribution] = []
    for fname, fval, sval in zip(feature_names, row_vals, row_shap):
        contribs.append(
            FeatureContribution(
                feature=fname,
                feature_value=round(float(fval), 4),
                shap_value=round(float(sval), 4),
                direction="RISK_INCREASING" if sval >= 0 else "PROTECTIVE",
            )
        )

    pos_drivers = sorted([c for c in contribs if c.shap_value > 0], key=lambda x: x.shap_value, reverse=True)[:top_k]
    neg_drivers = sorted([c for c in contribs if c.shap_value < 0], key=lambda x: x.shap_value)[:top_k]

    return PatientShapExplanation(
        patient_id=patient_id,
        base_value_logit=round(base_val, 4),
        predicted_risk_prob=round(pred_prob, 4),
        top_risk_drivers=pos_drivers,
        top_protective_drivers=neg_drivers,
    )


def compute_global_feature_importance(
    model: xgb.XGBClassifier,
    X: pd.DataFrame,
    feature_names: List[str],
    top_k: int = 10,
) -> List[Dict[str, Any]]:
    """Computes global mean(|SHAP|) importance ranking across a DataFrame."""
    X_sub = X[feature_names].astype(float)
    shap_matrix, _ = _compute_shap_matrix(model, X_sub)
    mean_abs = np.mean(np.abs(shap_matrix), axis=0)

    ranked = sorted(
        [{"feature": f, "mean_abs_shap": round(float(v), 4)} for f, v in zip(feature_names, mean_abs)],
        key=lambda d: d["mean_abs_shap"],
        reverse=True,
    )
    return ranked[:top_k]


def _subgroup_metrics(
    mask: np.ndarray,
    y_true: np.ndarray,
    y_prob: np.ndarray,
    threshold: float,
) -> Dict[str, Any]:
    count = int(mask.sum())
    if count == 0:
        return {"count": 0, "positives": 0, "selection_rate": None, "tpr_recall": None, "fpr": None, "roc_auc": None}

    yt = y_true[mask]
    yp_prob = y_prob[mask]
    yp = (yp_prob >= threshold).astype(int)

    pos = int(yt.sum())
    neg = int((yt == 0).sum())
    tpr = float(recall_score(yt, yp, zero_division=0)) if pos > 0 else None
    fpr = float(((yp == 1) & (yt == 0)).sum() / neg) if neg > 0 else None
    roc = float(roc_auc_score(yt, yp_prob)) if (pos > 0 and neg > 0) else None

    return {
        "count": count,
        "positives": pos,
        "selection_rate": round(float(yp.mean()), 4),
        "tpr_recall": round(tpr, 4) if tpr is not None else None,
        "fpr": round(fpr, 4) if fpr is not None else None,
        "roc_auc": round(roc, 4) if roc is not None else None,
    }


def run_fairness_audit(
    df_meta: pd.DataFrame,
    y_true: np.ndarray,
    y_prob: np.ndarray,
    threshold: float = 0.50,
) -> Dict[str, Any]:
    """Audits model fairness across Sex and Age subgroups (Equal Opportunity & Selection Rate)."""
    is_female = df_meta["is_female"].astype(int).to_numpy()
    ages = df_meta["age"].astype(int).to_numpy()

    sex_audit = {
        "Female": _subgroup_metrics(is_female == 1, y_true, y_prob, threshold),
        "Male": _subgroup_metrics(is_female == 0, y_true, y_prob, threshold),
    }

    age_audit = {
        "under_50": _subgroup_metrics(ages < 50, y_true, y_prob, threshold),
        "50_to_65": _subgroup_metrics((ages >= 50) & (ages <= 65), y_true, y_prob, threshold),
        "over_65": _subgroup_metrics(ages > 65, y_true, y_prob, threshold),
    }

    # Compute Equal Opportunity Gap (max TPR - min TPR) for Sex
    sex_tprs = [v["tpr_recall"] for v in sex_audit.values() if v["tpr_recall"] is not None]
    sex_tpr_gap = round(max(sex_tprs) - min(sex_tprs), 4) if len(sex_tprs) >= 2 else 0.0

    age_tprs = [v["tpr_recall"] for v in age_audit.values() if v["tpr_recall"] is not None]
    age_tpr_gap = round(max(age_tprs) - min(age_tprs), 4) if len(age_tprs) >= 2 else 0.0

    return {
        "threshold": threshold,
        "sex_subgroups": sex_audit,
        "age_subgroups": age_audit,
        "equal_opportunity_tpr_gap": {
            "sex": sex_tpr_gap,
            "age": age_tpr_gap,
        },
        "fairness_pass": bool(sex_tpr_gap <= 0.15 and age_tpr_gap <= 0.20),
    }
