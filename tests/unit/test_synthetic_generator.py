"""Unit tests for the Longitudinal CKD Generator."""

import pytest
import pandas as pd
from src.ingestion.synthetic_generator import LongitudinalCKDGenerator


class TestLongitudinalCKDGenerator:
    """Verifies clinical realism, schemas, and phenotype consistency."""

    @pytest.fixture
    def cohort_data(self):
        generator = LongitudinalCKDGenerator()
        return generator.generate_cohort(n_patients=50)

    def test_cohort_generation_shapes_and_columns(self, cohort_data):
        patients_df, labs_df, meds_df = cohort_data
        
        assert len(patients_df) == 50
        assert len(labs_df) >= 150  # 3 to 6 visits per patient
        assert len(meds_df) > 0

        # Verify key patient columns
        expected_patient_cols = {
            "patient_id", "age", "sex", "is_female", "phenotype_ground_truth",
            "has_diabetes", "has_hypertension", "prior_aki", "target_annual_slope"
        }
        assert expected_patient_cols.issubset(patients_df.columns)

        # Verify key lab columns
        expected_lab_cols = {
            "lab_event_id", "patient_id", "visit_index", "measurement_date",
            "serum_creatinine", "egfr_calculated", "uacr", "kdigo_g_stage", "kdigo_a_stage"
        }
        assert expected_lab_cols.issubset(labs_df.columns)

    def test_clinical_bounds(self, cohort_data):
        patients_df, labs_df, _ = cohort_data

        # Adult ages only
        assert (patients_df["age"] >= 18).all()
        assert (patients_df["age"] <= 100).all()

        # Creatinine and eGFR bounds
        assert (labs_df["serum_creatinine"] > 0.2).all()
        assert (labs_df["serum_creatinine"] < 15.0).all()
        assert (labs_df["egfr_calculated"] >= 5.0).all()

    def test_rapid_progressors_have_steeper_slopes(self, cohort_data):
        patients_df, _, _ = cohort_data
        rapid = patients_df[patients_df["phenotype_ground_truth"] == "RAPID_PROGRESSOR"]
        stable = patients_df[patients_df["phenotype_ground_truth"] == "STABLE"]

        assert len(rapid) > 0
        assert len(stable) > 0

        # Rapid progressors must have target slopes < -5.0
        assert (rapid["target_annual_slope"] < -5.0).all()
        # Stable patients must have gentle slopes > -2.0
        assert (stable["target_annual_slope"] >= -2.0).all()
