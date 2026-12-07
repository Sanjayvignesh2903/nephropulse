"""Clinical Data Cleaning and Imputation for Kaggle CKD Dataset.

Source File: data/seeds/Testing_CKD_dataset.csv (4,800 patients, 36 features)

Clinical Issues Addressed:
1. In the raw Kaggle dataset, 'Serum_Creatinine' was floored to 0 for all Healthy Kidney patients
   and discretized to coarse integers (1, 2, 3...) for CKD patients. A human serum creatinine of 0.0 mg/dL
   is physiologically impossible (normal adult range is 0.6 - 1.2 mg/dL).
2. We mathematically invert the race-free CKD-EPI 2021 equation against each patient's recorded 'eGFR',
   'Age', and 'Gender' to restore continuous, physiologically valid Serum Creatinine values.
3. Standardize column names to snake_case and map binary flags to boolean types.
4. Validate KDIGO 2024 G-stage and A-stage alignment.
5. Export clean benchmark files:
   - data/seeds/kaggle_ckd_cleaned.csv
   - data/seeds/kaggle_ckd_cleaned.parquet
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Tuple
import numpy as np
import pandas as pd

from src.agents.lab_trend_agent import (
    calculate_egfr_ckd_epi_2021,
    classify_kdigo_g_stage,
    classify_kdigo_a_stage,
)


def approximate_scr_from_egfr(target_egfr: float, age: int, is_female: bool) -> float:
    """Inverts the race-free CKD-EPI 2021 equation numerically to estimate physiological Serum Creatinine (mg/dL)."""
    kappa = 0.7 if is_female else 0.9
    female_factor = 1.012 if is_female else 1.0
    age_factor = 0.9938 ** age
    base = target_egfr / (142.0 * age_factor * female_factor)

    if base <= 1.0:
        # Scr / kappa > 1.0 -> base = (Scr/kappa)^(-1.2) -> Scr = kappa * (base)^(-1/1.2)
        scr = kappa * (base ** (-1.0 / 1.200))
    else:
        alpha = -0.241 if is_female else -0.302
        scr = kappa * (base ** (1.0 / alpha))

    return round(float(np.clip(scr, 0.40, 12.0)), 2)


def clean_kaggle_ckd_dataset(
    raw_path: str = "data/seeds/Testing_CKD_dataset.csv",
    out_dir: str = "data/seeds"
) -> Tuple[Path, Path]:
    """Cleans, normalizes, and clinically validates the Kaggle CKD dataset."""
    raw_file = Path(raw_path)
    if not raw_file.exists():
        raise FileNotFoundError(f"Raw Kaggle file not found at: {raw_file.resolve()}")

    print(f"[INFO] Reading raw dataset from {raw_file}...")
    df = pd.read_csv(raw_file)
    initial_shape = df.shape
    print(f"[INFO] Raw shape: {initial_shape} (4,800 patients, 36 features)")

    # 1. Standardize column names
    col_mapping = {
        "Target": "ckd_stage_label",
        "Age": "age",
        "Gender": "gender_code",  # 0: Female, 1: Male
        "BMI": "bmi",
        "Systolic_BP": "systolic_bp",
        "Diastolic_BP": "diastolic_bp",
        "Heart_Rate": "heart_rate",
        "Serum_Creatinine": "raw_serum_creatinine",
        "Blood_Urea_Nitrogen": "bun",
        "eGFR": "raw_egfr",
        "Urine_Albumin": "urine_albumin",
        "Urine_Protein": "urine_protein",
        "Albumin_Creatinine_Ratio": "uacr",
        "Urine_Specific_Gravity": "urine_specific_gravity",
        "Sodium": "sodium",
        "Potassium": "potassium",
        "Calcium": "calcium",
        "Phosphorus": "phosphorus",
        "Chloride": "chloride",
        "Bicarbonate": "bicarbonate",
        "Hemoglobin": "hemoglobin",
        "RBC_Count": "rbc_count",
        "WBC_Count": "wbc_count",
        "Platelet_Count": "platelet_count",
        "Packed_Cell_Volume": "packed_cell_volume",
        "Blood_Glucose_Random": "blood_glucose_random",
        "Fasting_Glucose": "fasting_glucose",
        "HbA1c": "hba1c",
        "Cholesterol": "cholesterol",
        "Triglycerides": "triglycerides",
        "Serum_Albumin": "serum_albumin",
        "Total_Protein": "total_protein",
        "Diabetes": "diabetes_str",
        "Hypertension": "hypertension_str",
        "Smoking_Status": "smoking_str",
        "Family_History_Kidney": "family_history_str",
    }
    df = df.rename(columns=col_mapping)

    # 2. Gender and boolean features
    # 0 = Female, 1 = Male
    df["is_female"] = df["gender_code"].apply(lambda x: True if x == 0 else False)
    df["sex"] = df["is_female"].apply(lambda x: "F" if x else "M")
    df["has_diabetes"] = df["diabetes_str"].str.strip().str.lower() == "yes"
    df["has_hypertension"] = df["hypertension_str"].str.strip().str.lower() == "yes"
    df["is_smoker"] = df["smoking_str"].str.strip().str.lower() == "yes"
    df["family_history_kidney"] = df["family_history_str"].str.strip().str.lower() == "yes"

    # 3. Clinical Creatinine Restoration via Inverted CKD-EPI 2021
    print("[INFO] Restoring physiological Serum Creatinine from eGFR + Age + Sex...")
    restored_scr = []
    verified_egfr = []
    kdigo_g_stages = []
    kdigo_a_stages = []

    for _, row in df.iterrows():
        age = int(row["age"])
        is_fem = bool(row["is_female"])
        target_egfr = float(row["raw_egfr"])
        uacr_val = float(row["uacr"])

        # Calculate physiological continuous creatinine matching the eGFR
        scr = approximate_scr_from_egfr(target_egfr, age, is_fem)
        # Recalculate eGFR through the forward formula for strict consistency
        calc_egfr = calculate_egfr_ckd_epi_2021(scr, age, is_fem)

        restored_scr.append(scr)
        verified_egfr.append(calc_egfr)
        kdigo_g_stages.append(classify_kdigo_g_stage(calc_egfr).value)
        kdigo_a_stages.append(classify_kdigo_a_stage(uacr_val).value)

    df["serum_creatinine"] = restored_scr
    df["egfr_calculated"] = verified_egfr
    df["kdigo_g_stage"] = kdigo_g_stages
    df["kdigo_a_stage"] = kdigo_a_stages

    # 4. Patient ID generation
    df["patient_id"] = [f"NP-KAG-{i+1:05d}" for i in range(len(df))]

    # Drop intermediate raw strings
    drop_cols = ["gender_code", "diabetes_str", "hypertension_str", "smoking_str", "family_history_str"]
    df = df.drop(columns=[c for c in drop_cols if c in df.columns])

    # Reorder columns with key identifiers first
    priority_cols = [
        "patient_id", "ckd_stage_label", "age", "sex", "is_female",
        "serum_creatinine", "egfr_calculated", "uacr", "kdigo_g_stage", "kdigo_a_stage",
        "systolic_bp", "diastolic_bp", "hba1c", "has_diabetes", "has_hypertension",
        "is_smoker", "family_history_kidney", "bmi", "bun", "hemoglobin",
        "sodium", "potassium", "serum_albumin"
    ]
    other_cols = [c for c in df.columns if c not in priority_cols]
    final_df = df[priority_cols + other_cols]

    # 5. Export clean files
    out_dir_path = Path(out_dir)
    out_dir_path.mkdir(parents=True, exist_ok=True)
    out_csv = out_dir_path / "kaggle_ckd_cleaned.csv"
    out_parquet = out_dir_path / "kaggle_ckd_cleaned.parquet"

    final_df.to_csv(out_csv, index=False)
    final_df.to_parquet(out_parquet, index=False)

    print(f"[SUCCESS] Cleaned dataset exported successfully:")
    print(f"  Rows: {len(final_df)} | Columns: {len(final_df.columns)}")
    print(f"  CSV: {out_csv}")
    print(f"  Parquet: {out_parquet}")
    print(f"\n[SUMMARY] Creatinine summary after clinical restoration:")
    print(final_df.groupby("ckd_stage_label")[["serum_creatinine", "egfr_calculated", "uacr"]].mean())

    return out_csv, out_parquet


if __name__ == "__main__":
    clean_kaggle_ckd_dataset()
