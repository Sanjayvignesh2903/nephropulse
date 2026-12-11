"""ML models, KFRE baseline, explainability, and feature engineering."""

from src.models.kfre_baseline import (
    calculate_kfre_4var,
    score_kfre_dataframe,
    KFREResult,
)
from src.models.feature_pipeline import (
    build_patient_feature_matrix,
    get_feature_columns,
)
from src.models.xgboost_risk import train_and_benchmark
from src.models.explainability import (
    explain_patient,
    compute_global_feature_importance,
    run_fairness_audit,
    PatientShapExplanation,
)
from src.models.registry import load_trained_model

__all__ = [
    "calculate_kfre_4var",
    "score_kfre_dataframe",
    "KFREResult",
    "build_patient_feature_matrix",
    "get_feature_columns",
    "train_and_benchmark",
    "explain_patient",
    "compute_global_feature_importance",
    "run_fairness_audit",
    "PatientShapExplanation",
    "load_trained_model",
]
