"""4-Variable Kidney Failure Risk Equation (KFRE) Clinical Baseline.

Implements the validated Tangri et al. 4-variable KFRE (JAMA 2011; JAMA 2016)
using Age, Sex, eGFR, and UACR to predict 2-year and 5-year risk of progression
to kidney failure (end-stage renal disease requiring dialysis/transplant).

Used in NephroPulse as the clinical gold-standard benchmark against which our
longitudinal XGBoost model is evaluated.
"""

from __future__ import annotations

import math
from typing import Optional
import numpy as np
import pandas as pd
from pydantic import BaseModel, Field


# Tangri et al. (JAMA 2016) calibrated 4-variable coefficients (North American / global reference)
_BETA_AGE = -0.2201
_BETA_MALE = 0.2467
_BETA_EGFR = -0.5567
_BETA_LN_UACR = 0.4510

_REF_AGE_SCALED = 7.036      # Age / 10
_REF_MALE = 0.5642
_REF_EGFR_SCALED = 7.222     # eGFR / 5
_REF_LN_UACR = 5.137

# Baseline survival probabilities S0(t)
_S0_2YR = 0.9832
_S0_5YR = 0.9365


class KFREResult(BaseModel):
    """Structured 2-year and 5-year KFRE risk prediction."""
    age: int
    is_female: bool
    egfr: float
    uacr: float
    linear_predictor: float
    risk_2yr_prob: float = Field(..., ge=0.0, le=1.0, description="2-year kidney failure probability [0, 1]")
    risk_5yr_prob: float = Field(..., ge=0.0, le=1.0, description="5-year kidney failure probability [0, 1]")
    risk_2yr_pct: float = Field(..., ge=0.0, le=100.0)
    risk_5yr_pct: float = Field(..., ge=0.0, le=100.0)
    kfre_tier: str = Field(..., description="LOW (<3% 5-yr), MODERATE (3-10%), HIGH (10-40%), VERY_HIGH (>40%)")


def _classify_kfre_tier(risk_5yr_prob: float) -> str:
    """Categorizes 5-year KFRE probability into actionable nephrology referral tiers."""
    if risk_5yr_prob >= 0.40:
        return "VERY_HIGH"
    elif risk_5yr_prob >= 0.10:
        return "HIGH"
    elif risk_5yr_prob >= 0.03:
        return "MODERATE"
    return "LOW"


def calculate_kfre_4var(
    age: int,
    is_female: bool,
    egfr: float,
    uacr: float,
) -> KFREResult:
    """Computes 2-year and 5-year kidney failure risk using the 4-variable KFRE.

    Formula:
        LP = -0.2201*(Age/10 - 7.036) + 0.2467*(Male - 0.5642)
             - 0.5567*(eGFR/5 - 7.222) + 0.4510*(ln(UACR) - 5.137)
        Risk(t) = 1 - S0(t)^exp(LP)

    Parameters:
        age: Patient age in years (>= 18)
        is_female: True if female, False if male
        egfr: Estimated Glomerular Filtration Rate in mL/min/1.73m² (> 0)
        uacr: Urine Albumin-to-Creatinine Ratio in mg/g (>= 0)
    """
    if age < 18:
        raise ValueError(f"KFRE requires adult age >= 18, got {age}")
    if egfr <= 0.0:
        raise ValueError(f"eGFR must be positive, got {egfr}")
    if uacr < 0.0:
        raise ValueError(f"UACR cannot be negative, got {uacr}")

    is_male = 0.0 if is_female else 1.0
    # Clamp UACR at >= 1.0 mg/g to keep log(UACR) clinically well-behaved for zero readings
    safe_uacr = max(float(uacr), 1.0)

    lp = (
        _BETA_AGE * ((age / 10.0) - _REF_AGE_SCALED)
        + _BETA_MALE * (is_male - _REF_MALE)
        + _BETA_EGFR * ((egfr / 5.0) - _REF_EGFR_SCALED)
        + _BETA_LN_UACR * (math.log(safe_uacr) - _REF_LN_UACR)
    )

    exp_lp = math.exp(lp)
    risk_2yr = float(np.clip(1.0 - (_S0_2YR ** exp_lp), 0.0, 1.0))
    risk_5yr = float(np.clip(1.0 - (_S0_5YR ** exp_lp), 0.0, 1.0))

    return KFREResult(
        age=int(age),
        is_female=bool(is_female),
        egfr=round(float(egfr), 2),
        uacr=round(float(uacr), 2),
        linear_predictor=round(lp, 4),
        risk_2yr_prob=round(risk_2yr, 6),
        risk_5yr_prob=round(risk_5yr, 6),
        risk_2yr_pct=round(risk_2yr * 100.0, 2),
        risk_5yr_pct=round(risk_5yr * 100.0, 2),
        kfre_tier=_classify_kfre_tier(risk_5yr),
    )


def score_kfre_dataframe(
    df: pd.DataFrame,
    age_col: str = "age",
    female_col: str = "is_female",
    egfr_col: str = "egfr_latest",
    uacr_col: str = "uacr_latest",
) -> pd.DataFrame:
    """Vectorized batch scoring of 4-variable KFRE across a patient DataFrame."""
    required = {age_col, female_col, egfr_col, uacr_col}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns for KFRE scoring: {sorted(missing)}")

    out = df.copy()
    ages = out[age_col].astype(float).to_numpy()
    males = (~out[female_col].astype(bool)).astype(float).to_numpy()
    egfrs = np.clip(out[egfr_col].astype(float).to_numpy(), 1.0, 200.0)
    uacrs = np.clip(out[uacr_col].astype(float).to_numpy(), 1.0, 20000.0)

    lp = (
        _BETA_AGE * ((ages / 10.0) - _REF_AGE_SCALED)
        + _BETA_MALE * (males - _REF_MALE)
        + _BETA_EGFR * ((egfrs / 5.0) - _REF_EGFR_SCALED)
        + _BETA_LN_UACR * (np.log(uacrs) - _REF_LN_UACR)
    )
    exp_lp = np.exp(lp)

    risk_2yr = np.clip(1.0 - (_S0_2YR ** exp_lp), 0.0, 1.0)
    risk_5yr = np.clip(1.0 - (_S0_5YR ** exp_lp), 0.0, 1.0)

    out["kfre_2yr_prob"] = np.round(risk_2yr, 6)
    out["kfre_5yr_prob"] = np.round(risk_5yr, 6)
    out["kfre_2yr_pct"] = np.round(risk_2yr * 100.0, 2)
    out["kfre_5yr_pct"] = np.round(risk_5yr * 100.0, 2)
    out["kfre_tier"] = [_classify_kfre_tier(float(r)) for r in risk_5yr]
    return out
