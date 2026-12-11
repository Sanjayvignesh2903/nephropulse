"""Unit tests for 4-Variable KFRE Baseline and Longitudinal Feature Pipeline."""

import pandas as pd
import pytest

from src.models.kfre_baseline import calculate_kfre_4var, score_kfre_dataframe
from src.models.feature_pipeline import build_patient_feature_matrix, get_feature_columns


class TestKFREBaseline:
    """Validates Tangri et al. 4-variable KFRE implementation."""

    def test_high_risk_stage4_patient(self):
        # 65yo male, eGFR 22, UACR 600 mg/g -> should show elevated 2yr & 5yr risk
        res = calculate_kfre_4var(age=65, is_female=False, egfr=22.0, uacr=600.0)
        assert 0.10 < res.risk_2yr_prob < 0.60
        assert 0.30 < res.risk_5yr_prob < 0.90
        assert res.risk_5yr_prob > res.risk_2yr_prob
        assert res.kfre_tier in ("HIGH", "VERY_HIGH")

    def test_early_stage_silent_progressor_has_low_kfre(self):
        # Proves clinical thesis: Stage 2 patient (eGFR 67.4, UACR 51.7) gets LOW KFRE
        # despite rapid longitudinal slope.
        res = calculate_kfre_4var(age=53, is_female=True, egfr=67.36, uacr=51.7)
        assert res.risk_2yr_prob < 0.01
        assert res.risk_5yr_prob < 0.03
        assert res.kfre_tier == "LOW"

    def test_male_risk_higher_than_female_same_labs(self):
        female = calculate_kfre_4var(age=60, is_female=True, egfr=35.0, uacr=200.0)
        male = calculate_kfre_4var(age=60, is_female=False, egfr=35.0, uacr=200.0)
        assert male.risk_5yr_prob > female.risk_5yr_prob

    def test_batch_dataframe_matches_scalar(self):
        df = pd.DataFrame([
            {"age": 53, "is_female": True, "egfr_latest": 67.36, "uacr_latest": 51.7},
            {"age": 65, "is_female": False, "egfr_latest": 22.0, "uacr_latest": 600.0},
        ])
        scored = score_kfre_dataframe(df)
        s0 = calculate_kfre_4var(53, True, 67.36, 51.7)
        s1 = calculate_kfre_4var(65, False, 22.0, 600.0)
        assert scored.loc[0, "kfre_2yr_prob"] == pytest.approx(s0.risk_2yr_prob, abs=1e-5)
        assert scored.loc[1, "kfre_5yr_prob"] == pytest.approx(s1.risk_5yr_prob, abs=1e-5)

    def test_invalid_inputs_raise_value_error(self):
        with pytest.raises(ValueError):
            calculate_kfre_4var(age=15, is_female=False, egfr=80.0, uacr=10.0)
        with pytest.raises(ValueError):
            calculate_kfre_4var(age=50, is_female=False, egfr=0.0, uacr=10.0)
        with pytest.raises(ValueError):
            calculate_kfre_4var(age=50, is_female=False, egfr=80.0, uacr=-5.0)


class TestFeaturePipeline:
    """Validates feature engineering, zero-leakage rules, and holdout slicing."""

    def test_zero_oracle_leakage_in_feature_columns(self):
        feat_cols = set(get_feature_columns())
        forbidden_oracle_cols = {
            "patient_id",
            "target_annual_slope",
            "phenotype_ground_truth",
            "baseline_egfr",
            "baseline_scr",
            "baseline_uacr",
            "target_rapid_progressor",
            "target_any_progressor",
            "observed_full_egfr_drop",
        }
        assert feat_cols.isdisjoint(forbidden_oracle_cols)

    def test_holdout_last_visit_reduces_visit_count_and_avoids_nulls(self):
        pts = pd.read_parquet("data/raw/patients.parquet").head(25)
        sub_ids = set(pts["patient_id"])
        labs = pd.read_parquet("data/raw/longitudinal_labs.parquet")
        labs = labs[labs["patient_id"].isin(sub_ids)]
        meds = pd.read_parquet("data/raw/claims_medications.parquet")
        meds = meds[meds["patient_id"].isin(sub_ids)]

        df_holdout = build_patient_feature_matrix(pts, labs, meds, holdout_last_visit=True)
        df_full = build_patient_feature_matrix(pts, labs, meds, holdout_last_visit=False)

        assert len(df_holdout) == 25
        assert len(df_full) == 25
        # Every patient in holdout mode must have strictly 1 fewer visit than full history
        assert (df_holdout["visit_count"] == df_full["visit_count"] - 1).all()

        # Zero missing values in ML feature columns
        feat_cols = get_feature_columns()
        assert not df_holdout[feat_cols].isnull().any().any()
        assert not df_full[feat_cols].isnull().any().any()
