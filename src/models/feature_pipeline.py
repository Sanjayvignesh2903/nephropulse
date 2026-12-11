"""Longitudinal Feature Engineering Pipeline for NephroPulse.

Transforms raw patient demographics, longitudinal lab events, and pharmacy claims
into a clean, leak-free patient-level feature matrix ready for:
  1. 4-Variable KFRE baseline benchmarking.
  2. XGBoost risk modeling & TreeSHAP explainability.
  3. Real-time Nurse HIL Worklist triage scoring.

Leakage Safeguards:
- Strictly excludes simulation oracle columns (`target_annual_slope`,
  `phenotype_ground_truth`, `baseline_egfr`, `baseline_scr`, `baseline_uacr`).
- Supports `holdout_last_visit=True` for temporal train/eval splitting: features are
  computed strictly from visits `1 .. (N-1)` while target labels capture whether the
  patient is a rapid/clinical progressor through the follow-up horizon.
"""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional, Tuple
import numpy as np
import pandas as pd

from src.agents.lab_trend_agent import (
    LabMeasurement,
    compute_longitudinal_slopes,
)
from src.models.kfre_baseline import calculate_kfre_4var


# Strictly curated ML feature columns (zero identifiers, zero oracle targets)
FEATURE_COLUMNS: List[str] = [
    # Demographics & Baseline Clinical Context
    "age",
    "is_female",
    "bmi",
    "has_diabetes",
    "has_hypertension",
    "prior_aki",
    # Observed Renal Trajectory (from Longitudinal Labs)
    "egfr_first_obs",
    "egfr_latest",
    "egfr_total_change",
    "egfr_slope_annualized",
    "egfr_volatility_std",
    "egfr_last_step_delta",
    "scr_latest",
    "scr_delta",
    # Albuminuria & Trajectory
    "uacr_latest",
    "uacr_log_latest",
    "uacr_slope_annualized",
    "uacr_ratio_latest_to_first",
    # Vitals & Metabolic Panel
    "sbp_latest",
    "sbp_mean",
    "sbp_max",
    "dbp_mean",
    "hba1c_latest",
    "hba1c_mean",
    "bun_latest",
    "hemoglobin_latest",
    "potassium_latest",
    "sodium_latest",
    # Observation Density
    "visit_count",
    "observation_days",
    # Pharmacy / Medication Exposure
    "active_nsaid",
    "active_raas",
    "active_sglt2i",
    "nsaid_without_raas",
    # Clinical Gold-Standard Feature (for comparative & ensemble benchmarking)
    "kfre_2yr_prob",
    "kfre_5yr_prob",
]


def get_feature_columns() -> List[str]:
    """Returns the canonical ordered list of ML model input features."""
    return list(FEATURE_COLUMNS)


def _extract_single_patient_features(
    p_row: pd.Series,
    p_labs: pd.DataFrame,
    p_meds: pd.DataFrame,
    holdout_last_visit: bool = False,
) -> Optional[dict]:
    """Computes longitudinal, lab, medication, and KFRE features for one patient."""
    sorted_labs = p_labs.sort_values(["day_offset", "visit_index"]).reset_index(drop=True)
    if len(sorted_labs) < 2:
        return None

    full_latest_egfr = float(sorted_labs.iloc[-1]["egfr_calculated"])
    full_first_egfr = float(sorted_labs.iloc[0]["egfr_calculated"])
    full_drop = full_latest_egfr - full_first_egfr

    if holdout_last_visit:
        if len(sorted_labs) < 3:
            # Need at least 2 feature visits prior to the held-out final visit
            obs_labs = sorted_labs.iloc[:-1]
        else:
            obs_labs = sorted_labs.iloc[:-1]
        cutoff_date = str(obs_labs.iloc[-1]["measurement_date"])
    else:
        obs_labs = sorted_labs
        cutoff_date = str(obs_labs.iloc[-1]["measurement_date"])

    # Compute longitudinal slopes strictly from observation window
    lab_objs = [
        LabMeasurement(
            measurement_date=row["measurement_date"],
            serum_creatinine=float(row["serum_creatinine"]),
            uacr=float(row["uacr"]),
            egfr_calculated=float(row["egfr_calculated"]),
        )
        for _, row in obs_labs.iterrows()
    ]
    slope_res = compute_longitudinal_slopes(lab_objs, prefer_theil_sen=True)

    first_row = obs_labs.iloc[0]
    latest_row = obs_labs.iloc[-1]

    egfr_first = float(first_row["egfr_calculated"])
    egfr_latest = float(latest_row["egfr_calculated"])
    egfr_total_change = egfr_latest - egfr_first
    egfr_last_step_delta = (
        float(obs_labs.iloc[-1]["egfr_calculated"] - obs_labs.iloc[-2]["egfr_calculated"])
        if len(obs_labs) >= 2
        else 0.0
    )

    if slope_res is not None:
        egfr_slope = slope_res.egfr_slope_annualized
        egfr_vol = slope_res.egfr_volatility_std
        uacr_slope = slope_res.uacr_slope_annualized if slope_res.uacr_slope_annualized is not None else 0.0
        obs_days = slope_res.duration_days
    else:
        egfr_slope = 0.0
        egfr_vol = 0.0
        uacr_slope = 0.0
        obs_days = int(latest_row["day_offset"] - first_row["day_offset"])

    scr_latest = float(latest_row["serum_creatinine"])
    scr_first = float(first_row["serum_creatinine"])
    uacr_latest = float(latest_row["uacr"])
    uacr_first = max(float(first_row["uacr"]), 1.0)

    # Active medications up to cutoff date
    if len(p_meds) > 0:
        active_meds = p_meds[(p_meds["is_active"] == True) & (p_meds["prescribed_date"] <= cutoff_date)]
        cats = set(active_meds["category"].tolist())
    else:
        cats = set()

    active_nsaid = int("NEPHROTOXIC_NSAID" in cats)
    active_raas = int("RENAL_PROTECTIVE_RAAS" in cats)
    active_sglt2i = int("RENAL_PROTECTIVE_SGLT2I" in cats)
    nsaid_without_raas = int(active_nsaid == 1 and active_raas == 0)

    age = int(p_row["age"])
    is_female = bool(p_row["is_female"])
    kfre = calculate_kfre_4var(age=age, is_female=is_female, egfr=egfr_latest, uacr=uacr_latest)

    phenotype = str(p_row["phenotype_ground_truth"])

    return {
        "patient_id": str(p_row["patient_id"]),
        "age": age,
        "is_female": int(is_female),
        "bmi": float(p_row["bmi"]),
        "has_diabetes": int(bool(p_row["has_diabetes"])),
        "has_hypertension": int(bool(p_row["has_hypertension"])),
        "prior_aki": int(bool(p_row["prior_aki"])),
        "egfr_first_obs": round(egfr_first, 2),
        "egfr_latest": round(egfr_latest, 2),
        "egfr_total_change": round(egfr_total_change, 2),
        "egfr_slope_annualized": round(egfr_slope, 2),
        "egfr_volatility_std": round(egfr_vol, 2),
        "egfr_last_step_delta": round(egfr_last_step_delta, 2),
        "scr_latest": round(scr_latest, 2),
        "scr_delta": round(scr_latest - scr_first, 2),
        "uacr_latest": round(uacr_latest, 1),
        "uacr_log_latest": round(float(np.log1p(uacr_latest)), 4),
        "uacr_slope_annualized": round(uacr_slope, 2),
        "uacr_ratio_latest_to_first": round(uacr_latest / uacr_first, 3),
        "sbp_latest": int(latest_row["systolic_bp"]),
        "sbp_mean": round(float(obs_labs["systolic_bp"].mean()), 1),
        "sbp_max": int(obs_labs["systolic_bp"].max()),
        "dbp_mean": round(float(obs_labs["diastolic_bp"].mean()), 1),
        "hba1c_latest": float(latest_row["hba1c"]),
        "hba1c_mean": round(float(obs_labs["hba1c"].mean()), 2),
        "bun_latest": float(latest_row["bun"]),
        "hemoglobin_latest": float(latest_row["hemoglobin"]),
        "potassium_latest": float(latest_row["potassium"]),
        "sodium_latest": float(latest_row["sodium"]),
        "visit_count": int(len(obs_labs)),
        "observation_days": int(obs_days),
        "active_nsaid": active_nsaid,
        "active_raas": active_raas,
        "active_sglt2i": active_sglt2i,
        "nsaid_without_raas": nsaid_without_raas,
        "kfre_2yr_prob": kfre.risk_2yr_prob,
        "kfre_5yr_prob": kfre.risk_5yr_prob,
        "kfre_tier": kfre.kfre_tier,
        "latest_g_stage": str(latest_row["kdigo_g_stage"]),
        "latest_a_stage": str(latest_row["kdigo_a_stage"]),
        # Evaluation Targets (never included in FEATURE_COLUMNS)
        "phenotype_ground_truth": phenotype,
        "target_rapid_progressor": int(phenotype == "RAPID_PROGRESSOR"),
        "target_any_progressor": int(phenotype in ("RAPID_PROGRESSOR", "MODERATE_PROGRESSOR")),
        "observed_full_egfr_drop": round(full_drop, 2),
    }


def build_patient_feature_matrix(
    patients_df: pd.DataFrame,
    labs_df: pd.DataFrame,
    meds_df: pd.DataFrame,
    holdout_last_visit: bool = True,
) -> pd.DataFrame:
    """Builds the patient-level feature matrix from normalized raw cohort tables."""
    labs_grouped = {pid: grp for pid, grp in labs_df.groupby("patient_id")}
    meds_grouped = {pid: grp for pid, grp in meds_df.groupby("patient_id")} if len(meds_df) > 0 else {}

    rows = []
    empty_meds = pd.DataFrame(columns=["patient_id", "medication_name", "category", "is_active", "prescribed_date"])

    for _, p_row in patients_df.iterrows():
        pid = p_row["patient_id"]
        p_labs = labs_grouped.get(pid)
        if p_labs is None or len(p_labs) < 2:
            continue
        p_meds = meds_grouped.get(pid, empty_meds)
        feat = _extract_single_patient_features(
            p_row=p_row,
            p_labs=p_labs,
            p_meds=p_meds,
            holdout_last_visit=holdout_last_visit,
        )
        if feat is not None:
            rows.append(feat)

    return pd.DataFrame(rows)


def generate_and_save_features(
    raw_dir: str = "data/raw",
    processed_dir: str = "data/processed",
    holdout_last_visit: bool = True,
) -> Tuple[Path, Path]:
    """Reads raw cohort Parquet files, builds features, and persists to data/processed/."""
    raw_path = Path(raw_dir)
    proc_path = Path(processed_dir)
    proc_path.mkdir(parents=True, exist_ok=True)

    patients_df = pd.read_parquet(raw_path / "patients.parquet")
    labs_df = pd.read_parquet(raw_path / "longitudinal_labs.parquet")
    meds_df = pd.read_parquet(raw_path / "claims_medications.parquet")

    feat_df = build_patient_feature_matrix(
        patients_df=patients_df,
        labs_df=labs_df,
        meds_df=meds_df,
        holdout_last_visit=holdout_last_visit,
    )

    out_parquet = proc_path / "patient_features.parquet"
    out_csv = proc_path / "patient_features.csv"
    feat_df.to_parquet(out_parquet, index=False)
    feat_df.to_csv(out_csv, index=False)

    print(f"[SUCCESS] Built feature matrix: {feat_df.shape[0]} patients x {len(get_feature_columns())} ML features")
    print(f"  Holdout last visit mode: {holdout_last_visit}")
    print(f"  Rapid progressor prevalence: {feat_df['target_rapid_progressor'].mean():.1%}")
    print(f"  Saved to: {out_parquet}")
    return out_parquet, out_csv


if __name__ == "__main__":
    generate_and_save_features(holdout_last_visit=True)
