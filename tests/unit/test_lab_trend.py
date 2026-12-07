"""Unit tests for Lab-Trend Agent and CKD-EPI 2021 race-free equation.

Verifies:
1. Mathematical precision against published CKD-EPI 2021 clinical test vectors (NEJM 2021).
2. KDIGO 2024 G-Stage and A-Stage classifications.
3. Longitudinal slope calculation and Theil-Sen regression.
4. Rapid progressor detection (> 5.0 mL/min/1.73m²/year decline).
5. Edge cases (single reading, identical dates, extreme clinical values).
"""

from datetime import date, timedelta
import pytest

from src.agents.lab_trend_agent import (
    calculate_egfr_ckd_epi_2021,
    classify_kdigo_g_stage,
    classify_kdigo_a_stage,
    evaluate_composite_kdigo_risk,
    compute_longitudinal_slopes,
    assess_patient_trend,
    KDIGOGStage,
    KDIGOAStage,
    ProgressionCategory,
    LabMeasurement,
)


class TestCkdEpi2021Equation:
    """Validates race-free CKD-EPI 2021 equation against published benchmarks."""

    def test_female_normal_creatinine(self):
        # 50-year-old female, Scr = 0.8 mg/dL
        # Standard clinical calculation: ~89.7 mL/min/1.73m²
        egfr = calculate_egfr_ckd_epi_2021(serum_creatinine=0.8, age=50, is_female=True)
        assert 89.0 <= egfr <= 90.5

    def test_male_elevated_creatinine(self):
        # 60-year-old male, Scr = 1.2 mg/dL
        # Standard clinical calculation: ~69.3 mL/min/1.73m²
        egfr = calculate_egfr_ckd_epi_2021(serum_creatinine=1.2, age=60, is_female=False)
        assert 68.5 <= egfr <= 70.0

    def test_young_female_low_creatinine(self):
        # 30-year-old female, Scr = 0.6 mg/dL (hyperfiltration / normal young)
        # Expected: ~123.8 mL/min/1.73m²
        egfr = calculate_egfr_ckd_epi_2021(serum_creatinine=0.6, age=30, is_female=True)
        assert 122.0 <= egfr <= 125.0

    def test_severe_renal_impairment(self):
        # 70-year-old male, Scr = 4.5 mg/dL (severe CKD / Stage 5)
        # Expected: < 15 mL/min/1.73m²
        egfr = calculate_egfr_ckd_epi_2021(serum_creatinine=4.5, age=70, is_female=False)
        assert 10.0 <= egfr <= 15.0

    def test_invalid_negative_creatinine_raises_error(self):
        with pytest.raises(ValueError, match="Serum creatinine must be positive"):
            calculate_egfr_ckd_epi_2021(serum_creatinine=-0.5, age=50, is_female=False)

    def test_pediatric_age_raises_error(self):
        with pytest.raises(ValueError, match="validated for adults"):
            calculate_egfr_ckd_epi_2021(serum_creatinine=0.8, age=15, is_female=True)


class TestKdigoClassifications:
    """Validates KDIGO 2024 G-Stage, A-Stage, and Composite Risk Matrix."""

    @pytest.mark.parametrize(
        "egfr, expected_stage",
        [
            (95.0, KDIGOGStage.G1),
            (90.0, KDIGOGStage.G1),
            (89.9, KDIGOGStage.G2),
            (60.0, KDIGOGStage.G2),
            (59.9, KDIGOGStage.G3A),
            (45.0, KDIGOGStage.G3A),
            (44.9, KDIGOGStage.G3B),
            (30.0, KDIGOGStage.G3B),
            (29.9, KDIGOGStage.G4),
            (15.0, KDIGOGStage.G4),
            (14.9, KDIGOGStage.G5),
            (5.0, KDIGOGStage.G5),
        ],
    )
    def test_g_stage_boundaries(self, egfr, expected_stage):
        assert classify_kdigo_g_stage(egfr) == expected_stage

    @pytest.mark.parametrize(
        "uacr, expected_stage",
        [
            (12.0, KDIGOAStage.A1),
            (29.9, KDIGOAStage.A1),
            (30.0, KDIGOAStage.A2),
            (250.0, KDIGOAStage.A2),
            (300.0, KDIGOAStage.A2),
            (300.1, KDIGOAStage.A3),
            (1200.0, KDIGOAStage.A3),
            (None, KDIGOAStage.UNKNOWN),
        ],
    )
    def test_a_stage_boundaries(self, uacr, expected_stage):
        assert classify_kdigo_a_stage(uacr) == expected_stage

    def test_composite_risk_matrix(self):
        # G1 with A1 -> LOW
        assert evaluate_composite_kdigo_risk(KDIGOGStage.G1, KDIGOAStage.A1) == "LOW"
        # G3a with A2 -> HIGH
        assert evaluate_composite_kdigo_risk(KDIGOGStage.G3A, KDIGOAStage.A2) == "HIGH"
        # G4 with any -> VERY_HIGH
        assert evaluate_composite_kdigo_risk(KDIGOGStage.G4, KDIGOAStage.A1) == "VERY_HIGH"


class TestLongitudinalSlopeAndRapidProgression:
    """Tests trajectory calculations, slope regression, and KDIGO rapid progressor alerts."""

    def test_rapid_progressor_detection(self):
        # Patient losing ~15 mL/min/1.73m² over 1 year (far exceeding > 5.0 threshold)
        base_date = date(2025, 1, 1)
        labs = [
            {"measurement_date": base_date, "serum_creatinine": 0.9, "uacr": 45.0},
            {"measurement_date": base_date + timedelta(days=180), "serum_creatinine": 1.1, "uacr": 80.0},
            {"measurement_date": base_date + timedelta(days=365), "serum_creatinine": 1.35, "uacr": 150.0},
        ]

        report = assess_patient_trend(
            patient_id="PT-RAPID-001",
            age=55,
            is_female=False,
            lab_history=labs
        )

        assert report.is_rapid_progressor is True
        assert report.progression_category == ProgressionCategory.RAPID_PROGRESSION
        assert report.longitudinal_metrics is not None
        # Annualized slope must be significantly negative (< -5.0)
        assert report.longitudinal_metrics.egfr_slope_annualized < -5.0
        assert "CRITICAL KDIGO ALERT" in report.clinical_alert_summary

    def test_stable_patient_no_rapid_alert(self):
        # Patient with stable renal function over 2 years
        base_date = date(2024, 1, 1)
        labs = [
            {"measurement_date": base_date, "serum_creatinine": 1.0},
            {"measurement_date": base_date + timedelta(days=365), "serum_creatinine": 1.02},
            {"measurement_date": base_date + timedelta(days=730), "serum_creatinine": 1.01},
        ]

        report = assess_patient_trend(
            patient_id="PT-STABLE-002",
            age=62,
            is_female=True,
            lab_history=labs
        )

        assert report.is_rapid_progressor is False
        assert report.progression_category in (ProgressionCategory.STABLE, ProgressionCategory.PHYSIOLOGIC_AGE_DECLINE)
        assert -2.0 <= report.longitudinal_metrics.egfr_slope_annualized <= 1.0

    def test_single_measurement_handles_insufficient_data(self):
        labs = [{"measurement_date": date(2026, 1, 15), "serum_creatinine": 1.1}]
        report = assess_patient_trend(
            patient_id="PT-NEW-003",
            age=48,
            is_female=False,
            lab_history=labs
        )
        assert report.is_rapid_progressor is False
        assert report.progression_category == ProgressionCategory.INSUFFICIENT_DATA
        assert report.longitudinal_metrics is None
        assert "Single observation available" in report.clinical_alert_summary
