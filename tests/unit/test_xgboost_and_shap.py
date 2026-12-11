"""Unit tests for XGBoost Risk Model, 4-Var KFRE Benchmark, TreeSHAP, and Fairness Audit."""

import pandas as pd
import pytest

from src.models.feature_pipeline import get_feature_columns
from src.models.xgboost_risk import train_and_benchmark
from src.models.explainability import explain_patient, run_fairness_audit


@pytest.fixture(scope="module")
def trained_bundle():
    features_df = pd.read_parquet("data/processed/patient_features.parquet")
    model, report, test_meta = train_and_benchmark(
        features_df=features_df,
        log_to_mlflow=False,
    )
    return model, report, test_meta, features_df


class TestXGBoostAndExplainability:
    """Validates end-to-end training, KFRE benchmarking, SHAP explanations, and fairness."""

    def test_xgboost_outperforms_kfre_baseline(self, trained_bundle):
        _, report, _, _ = trained_bundle
        xgb_m = report["xgboost_holdout"]
        kfre_m = report["kfre_4var_holdout"]

        assert xgb_m["roc_auc"] > kfre_m["roc_auc"]
        assert xgb_m["pr_auc"] > kfre_m["pr_auc"]
        assert xgb_m["early_stage_recall"] > kfre_m["early_stage_recall"]
        assert xgb_m["roc_auc"] >= 0.80

    def test_patient_shap_explanation_structure(self, trained_bundle):
        model, _, test_meta, _ = trained_bundle
        feature_cols = get_feature_columns()
        sample_row = test_meta.iloc[[0]]
        pid = str(sample_row.iloc[0]["patient_id"])

        exp = explain_patient(
            model=model,
            patient_features=sample_row,
            feature_names=feature_cols,
            patient_id=pid,
            top_k=5,
        )

        assert exp.patient_id == pid
        assert 0.0 <= exp.predicted_risk_prob <= 1.0
        assert len(exp.top_risk_drivers) + len(exp.top_protective_drivers) > 0
        for d in exp.top_risk_drivers:
            assert d.shap_value > 0
            assert d.direction == "RISK_INCREASING"

    def test_fairness_audit_reports_sex_and_age_subgroups(self, trained_bundle):
        _, _, test_meta, _ = trained_bundle
        fairness = run_fairness_audit(
            df_meta=test_meta,
            y_true=test_meta["target_rapid_progressor"].to_numpy(),
            y_prob=test_meta["xgb_risk_prob"].to_numpy(),
            threshold=0.35,
        )

        assert "Female" in fairness["sex_subgroups"]
        assert "Male" in fairness["sex_subgroups"]
        assert "under_50" in fairness["age_subgroups"]
        assert "50_to_65" in fairness["age_subgroups"]
        assert "over_65" in fairness["age_subgroups"]
        assert "sex" in fairness["equal_opportunity_tpr_gap"]
