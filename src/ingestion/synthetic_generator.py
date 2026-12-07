"""Longitudinal CKD Patient and Lab History Generator.

Generates realistic multi-year outpatient timelines with:
1. Core demographics (Age, Sex, Race/Ethnicity, BMI).
2. Comorbidities (Hypertension, Diabetes Type 2, Prior AKI, Smoking).
3. Longitudinal lab trajectories (Serum Creatinine, eGFR CKD-EPI 2021, UACR, HbA1c, Blood Pressure, BUN, Hemoglobin, Potassium).
4. Phenotypic progression profiles:
   - STABLE: Normal age-related decline (-0.5 to -1.0 mL/min/1.73m²/yr).
   - MODERATE_PROGRESSOR: Gradual decline (-2.0 to -3.5 mL/min/1.73m²/yr).
   - SILENT_RAPID_PROGRESSOR: Severe loss (> -5.0 to -15.0 mL/min/1.73m²/yr) catching early stage 1/2 decliners.
5. Pharmacy claims (ACEi/ARBs, SGLT2 inhibitors, chronic NSAIDs).

Seeds:
- Seamlessly uses data/seeds/kaggle_ckd_cleaned.parquet (4,800 patients) when available.
- Falls back to NHANES/KDIGO clinical statistical priors if seeds are missing.
"""

from __future__ import annotations

import os
import random
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import numpy as np
import pandas as pd

from src.agents.lab_trend_agent import (
    calculate_egfr_ckd_epi_2021,
    classify_kdigo_g_stage,
    classify_kdigo_a_stage,
)
from src.ingestion.clean_kaggle_seed import approximate_scr_from_egfr

# Seed for scientific reproducibility
RANDOM_SEED = 42
np.random.seed(RANDOM_SEED)
random.seed(RANDOM_SEED)


class LongitudinalCKDGenerator:
    """Simulates realistic longitudinal EHR cohorts with repeated lab and pharmacy events."""

    def __init__(self, data_seeds_dir: Optional[str] = None):
        self.seeds_dir = Path(data_seeds_dir or "data/seeds")
        self.clean_seed_parquet = self.seeds_dir / "kaggle_ckd_cleaned.parquet"
        self.clean_seed_csv = self.seeds_dir / "kaggle_ckd_cleaned.csv"
        self._cached_seeds: Optional[pd.DataFrame] = None

    def load_seed_patients(self) -> Optional[pd.DataFrame]:
        """Loads cleaned Kaggle seeds if present."""
        if self._cached_seeds is not None:
            return self._cached_seeds

        if self.clean_seed_parquet.exists():
            df = pd.read_parquet(self.clean_seed_parquet)
            print(f"[INFO] Using cleaned Kaggle seed from {self.clean_seed_parquet} ({len(df)} patients)")
            self._cached_seeds = df
            return df
        elif self.clean_seed_csv.exists():
            df = pd.read_csv(self.clean_seed_csv)
            print(f"[INFO] Using cleaned Kaggle seed from {self.clean_seed_csv} ({len(df)} patients)")
            self._cached_seeds = df
            return df
        return None

    def generate_cohort(
        self,
        n_patients: int = 1000,
        start_date: date = date(2023, 1, 1),
        duration_days: int = 730,  # 2 years
    ) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
        """Generates patient master, longitudinal labs, and pharmacy medication tables.
        
        Returns:
            (patients_df, labs_df, medications_df)
        """
        seed_df = self.load_seed_patients()

        patients: List[Dict] = []
        labs: List[Dict] = []
        medications: List[Dict] = []

        phenotypes = ["STABLE", "MODERATE_PROGRESSOR", "RAPID_PROGRESSOR"]
        phenotype_weights = [0.60, 0.25, 0.15]

        # If seed dataset exists, sample without replacement or with replacement if n_patients > len(seed_df)
        sampled_seeds = None
        if seed_df is not None:
            replace = n_patients > len(seed_df)
            sampled_seeds = seed_df.sample(n=n_patients, replace=replace, random_state=RANDOM_SEED).reset_index(drop=True)

        for i in range(1, n_patients + 1):
            patient_id = f"NP-PT-{i:05d}"
            
            # Select phenotype ground truth
            phenotype = np.random.choice(phenotypes, p=phenotype_weights)

            if sampled_seeds is not None:
                seed_row = sampled_seeds.iloc[i - 1]
                age = int(seed_row["age"])
                is_female = bool(seed_row["is_female"])
                sex_str = "F" if is_female else "M"
                has_diabetes = bool(seed_row["has_diabetes"])
                has_hypertension = bool(seed_row["has_hypertension"])
                bmi = float(seed_row.get("bmi", 27.5))
                base_sbp = int(seed_row.get("systolic_bp", 125))
                base_dbp = int(seed_row.get("diastolic_bp", 80))
                base_hba1c = float(seed_row.get("hba1c", 5.8))
                base_bun = float(seed_row.get("bun", 15.0))
                base_hemo = float(seed_row.get("hemoglobin", 13.5))
                base_potassium = float(seed_row.get("potassium", 4.2))
                base_sodium = float(seed_row.get("sodium", 139.0))
                prior_aki = bool(np.random.binomial(1, p=0.22 if phenotype == "RAPID_PROGRESSOR" else 0.04))

                # Baseline lab from seed
                baseline_egfr = float(seed_row["egfr_calculated"])
                baseline_uacr = float(seed_row["uacr"])

                # Determine trajectory slope based on assigned phenotype
                if phenotype == "RAPID_PROGRESSOR":
                    target_annual_slope = float(np.random.uniform(-14.0, -5.5))  # > 5 mL/min/yr decline
                elif phenotype == "MODERATE_PROGRESSOR":
                    target_annual_slope = float(np.random.uniform(-4.5, -2.0))
                else:  # STABLE
                    target_annual_slope = float(np.random.uniform(-1.0, 0.2))

                baseline_scr = approximate_scr_from_egfr(baseline_egfr, age, is_female)
            else:
                # Standalone fallback mode
                age = int(np.clip(np.random.normal(loc=58, scale=12), 25, 88))
                is_female = bool(random.choice([True, False]))
                sex_str = "F" if is_female else "M"
                has_diabetes = bool(np.random.binomial(1, p=0.42 if age > 50 else 0.20))
                has_hypertension = bool(np.random.binomial(1, p=0.65 if age > 50 else 0.35))
                prior_aki = bool(np.random.binomial(1, p=0.18 if phenotype == "RAPID_PROGRESSOR" else 0.04))
                bmi = float(round(np.clip(np.random.normal(28.0, 4.5), 18.5, 45.0), 1))
                base_sbp = int(np.clip(np.random.normal(138 if has_hypertension else 122, 10), 100, 195))
                base_dbp = int(np.clip(np.random.normal(86 if has_hypertension else 76, 8), 60, 115))
                base_hba1c = round(float(np.clip(np.random.normal(7.8 if has_diabetes else 5.4, 0.9), 4.5, 13.5)), 1)
                base_bun = 15.0
                base_hemo = 13.5
                base_potassium = 4.2
                base_sodium = 139.0

                if phenotype == "RAPID_PROGRESSOR":
                    baseline_egfr = float(np.clip(np.random.normal(loc=88, scale=12), 65, 115))
                    baseline_uacr = float(np.clip(np.random.exponential(scale=90) + 20, 15, 800))
                    target_annual_slope = float(np.random.uniform(-14.0, -5.5))
                elif phenotype == "MODERATE_PROGRESSOR":
                    baseline_egfr = float(np.clip(np.random.normal(loc=75, scale=14), 45, 100))
                    baseline_uacr = float(np.clip(np.random.exponential(scale=60) + 10, 10, 400))
                    target_annual_slope = float(np.random.uniform(-4.5, -2.0))
                else:
                    baseline_egfr = float(np.clip(np.random.normal(loc=92, scale=12), 60, 120))
                    baseline_uacr = float(np.clip(np.random.exponential(scale=15) + 5, 2, 80))
                    target_annual_slope = float(np.random.uniform(-1.0, 0.2))

                baseline_scr = approximate_scr_from_egfr(baseline_egfr, age, is_female)

            patients.append({
                "patient_id": patient_id,
                "age": age,
                "sex": sex_str,
                "is_female": is_female,
                "bmi": bmi,
                "phenotype_ground_truth": phenotype,
                "has_diabetes": has_diabetes,
                "has_hypertension": has_hypertension,
                "prior_aki": prior_aki,
                "target_annual_slope": round(target_annual_slope, 2),
                "baseline_egfr": round(baseline_egfr, 2),
                "baseline_scr": round(baseline_scr, 2),
                "baseline_uacr": round(baseline_uacr, 2),
            })

            # Longitudinal visit generation (3 to 6 visits across timeline)
            n_visits = random.randint(3, 6)
            visit_days = sorted(random.sample(range(0, duration_days), n_visits))
            visit_days[0] = 0

            for v_idx, day_offset in enumerate(visit_days):
                visit_date = start_date + timedelta(days=day_offset)
                time_years = day_offset / 365.25

                bio_noise = np.random.normal(0, 2.2)
                aki_dip = -8.0 if (prior_aki and 150 <= day_offset <= 280) else 0.0

                visit_egfr = max(5.0, baseline_egfr + (target_annual_slope * time_years) + bio_noise + aki_dip)
                visit_scr = approximate_scr_from_egfr(visit_egfr, age, is_female)
                calc_egfr = calculate_egfr_ckd_epi_2021(visit_scr, age, is_female)

                # UACR drifts upward if progressor
                uacr_drift = 1.0 + (0.35 * time_years if phenotype != "STABLE" else 0.04 * time_years)
                visit_uacr = round(min(5000.0, baseline_uacr * uacr_drift * np.random.uniform(0.92, 1.15)), 1)

                # Longitudinal vitals & labs
                sbp_noise = int(np.random.normal(0, 4))
                dbp_noise = int(np.random.normal(0, 3))
                hba1c_noise = round(float(np.random.normal(0, 0.2)), 2)
                bun_drift = round(float(base_bun + (1.2 * time_years if phenotype != "STABLE" else 0.0)), 1)

                labs.append({
                    "lab_event_id": f"EVT-{patient_id}-{v_idx+1:02d}",
                    "patient_id": patient_id,
                    "visit_index": v_idx + 1,
                    "measurement_date": visit_date.isoformat(),
                    "day_offset": day_offset,
                    "serum_creatinine": visit_scr,
                    "egfr_calculated": calc_egfr,
                    "uacr": visit_uacr,
                    "kdigo_g_stage": classify_kdigo_g_stage(calc_egfr).value,
                    "kdigo_a_stage": classify_kdigo_a_stage(visit_uacr).value,
                    "systolic_bp": base_sbp + sbp_noise,
                    "diastolic_bp": base_dbp + dbp_noise,
                    "hba1c": round(max(4.0, base_hba1c + hba1c_noise), 1),
                    "bun": bun_drift,
                    "hemoglobin": base_hemo,
                    "potassium": base_potassium,
                    "sodium": base_sodium,
                })

            # Pharmacy Claims
            uses_nsaids = bool(np.random.binomial(1, p=0.45 if phenotype == "RAPID_PROGRESSOR" else 0.15))
            uses_acei_arb = bool(np.random.binomial(1, p=0.55 if has_hypertension else 0.20))
            uses_sglt2i = bool(np.random.binomial(1, p=0.35 if has_diabetes else 0.08))

            if uses_nsaids:
                medications.append({
                    "patient_id": patient_id,
                    "medication_name": random.choice(["Ibuprofen", "Naproxen", "Meloxicam"]),
                    "category": "NEPHROTOXIC_NSAID",
                    "is_active": True,
                    "prescribed_date": (start_date + timedelta(days=random.randint(10, 100))).isoformat(),
                })
            if uses_acei_arb:
                medications.append({
                    "patient_id": patient_id,
                    "medication_name": random.choice(["Lisinopril", "Losartan", "Enalapril"]),
                    "category": "RENAL_PROTECTIVE_RAAS",
                    "is_active": True,
                    "prescribed_date": start_date.isoformat(),
                })
            if uses_sglt2i:
                medications.append({
                    "patient_id": patient_id,
                    "medication_name": random.choice(["Empagliflozin", "Dapagliflozin"]),
                    "category": "RENAL_PROTECTIVE_SGLT2I",
                    "is_active": True,
                    "prescribed_date": start_date.isoformat(),
                })

        patients_df = pd.DataFrame(patients)
        labs_df = pd.DataFrame(labs)
        meds_df = pd.DataFrame(medications)

        return patients_df, labs_df, meds_df


def generate_and_save_dataset(
    output_dir: str = "data/raw",
    n_patients: int = 1000
) -> Tuple[Path, Path, Path]:
    """Generates the cohort and saves in both Parquet and CSV formats."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    generator = LongitudinalCKDGenerator()
    patients_df, labs_df, meds_df = generator.generate_cohort(n_patients=n_patients)

    p_csv = out_path / "patients.csv"
    l_csv = out_path / "longitudinal_labs.csv"
    m_csv = out_path / "claims_medications.csv"

    patients_df.to_csv(p_csv, index=False)
    labs_df.to_csv(l_csv, index=False)
    meds_df.to_csv(m_csv, index=False)

    p_parquet = out_path / "patients.parquet"
    l_parquet = out_path / "longitudinal_labs.parquet"
    m_parquet = out_path / "claims_medications.parquet"

    patients_df.to_parquet(p_parquet, index=False)
    labs_df.to_parquet(l_parquet, index=False)
    meds_df.to_parquet(m_parquet, index=False)

    print(f"[SUCCESS] Longitudinal dataset generated from cleaned seed:")
    print(f"  Patients ({len(patients_df)}): {p_parquet}")
    print(f"  Labs ({len(labs_df)}): {l_parquet}")
    print(f"  Medications ({len(meds_df)}): {m_parquet}")

    return p_parquet, l_parquet, m_parquet


if __name__ == "__main__":
    generate_and_save_dataset()
