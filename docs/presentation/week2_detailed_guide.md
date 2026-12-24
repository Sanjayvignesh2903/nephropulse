# NephroPulse (PredictMed) — Complete Technical & Presentation Master Guide (Weeks 1–2)
**Team:** Team 6 — Fuego X | **Program:** Virtusa Jatayu Season 6 · Stage 2 (Use Case 2: PredictMed)  
**Mentor:** Padmavathi Venugopal | **Updated:** Dec 11, 2026

---

## 1. End-to-End Problem Statement (Why NephroPulse Exists)
Standard hospital **EHR (Electronic Health Record)** alerts and the gold-standard **4-variable KFRE (Kidney Failure Risk Equation)** suffer from three major flaws:
1. **Late Detection (`eGFR < 60` Trap):** Standard alerts only fire once eGFR drops below 60 mL/min/1.73m² (Stage 3+), when ~50% of kidney function is already lost.
2. **Static Snapshots:** Both EHR rules and KFRE only inspect one single visit (`Age, Sex, latest eGFR, latest UACR`) and ignore how fast kidney function is falling over time (`eGFR slope`), lab volatility, and nephrotoxic medications (**NSAIDs** like Ibuprofen/Naproxen vs. protective **SGLT2i / ACEi**).
3. **Alert Fatigue:** Threshold alerts offer no individualized risk drivers, causing clinicians to ignore >80% of alerts.

**NephroPulse's Solution:** Catch **"Silent Rapid Progressors"** in **Stage 1 & Stage 2** (`eGFR >= 60`) losing **> 5.0 mL/min/1.73m²/year** per **KDIGO 2024**, explain why with **TreeSHAP**, ground recommendations in **KDIGO 2024 RAG**, and enforce **Human-in-the-Loop (HIL)** nurse approval before any clinical action is dispatched.

---

## 2. Step-by-Step: How Data Was Audited, Cleaned & Generated

### Step 2A: Auditing & Repairing the Raw Kaggle Dataset (`src/ingestion/clean_kaggle_seed.py`)
1. **Raw Source:** `data/seeds/Testing_CKD_dataset.csv` (**4,800 patients, 36 clinical columns** across Healthy, Mild CKD, Moderate CKD, Severe CKD, and Kidney Failure).
2. **Critical Clinical Flaw Caught:** During exploratory data analysis, we discovered that **all 3,615 "Healthy Kidney" rows had `Serum_Creatinine = 0.0 mg/dL`**, and CKD stages were rounded to coarse integers (`1.0`, `2.0`, `4.0`, `7.0`). A human Serum Creatinine of `0.0 mg/dL` is physiologically impossible (normal adult range is `0.6–1.3 mg/dL`).
3. **How We Fixed It:**
   - Standardize all 36 raw columns to snake_case (`age`, `is_female`, `uacr`, `systolic_bp`, `diastolic_bp`, `hba1c`, `bun`, `hemoglobin`, `potassium`, `sodium`, `has_diabetes`, `has_hypertension`, etc.).
   - **Mathematical Inversion of CKD-EPI 2021:** For each patient, we took their recorded `eGFR`, `Age`, and `Sex`, and numerically inverted the **race-free CKD-EPI 2021** equation to reconstruct continuous, physiologically accurate `serum_creatinine` (`0.71 mg/dL` mean for Healthy, `1.06` Mild, `1.71` Moderate, `2.93` Severe, `6.00` Stage 5).
   - Recalculated forward eGFR via CKD-EPI 2021 and assigned **KDIGO 2024 G-stages (`G1–G5`)** and **A-stages (`A1–A3`)**.
   - Exported clean seed files: `data/seeds/kaggle_ckd_cleaned.parquet` and `.csv` (**4,800 rows × 42 columns**).

### Step 2B: Generating Multi-Year Longitudinal Visits (`src/ingestion/synthetic_generator.py`)
1. **Why Longitudinal Generation Was Needed:** Public Kaggle datasets only contain a single static row per patient—no visit dates exist, so you cannot compute eGFR velocity or simulate streaming lab events.
2. **How We Generated the Cohort:**
   - Sampled **1,000 realistic patient baselines** from the cleaned 4,800-patient Kaggle seed (`RANDOM_SEED = 42`).
   - Assigned 3 clinically realistic progression phenotypes:
     - **STABLE (`612` patients, ~61%):** Age-related decline (`-1.0 to +0.2 mL/min/yr`).
     - **MODERATE_PROGRESSOR (`245` patients, ~24.5%):** Gradual CKD loss (`-4.5 to -2.0 mL/min/yr`).
     - **RAPID_PROGRESSOR (`143` patients, ~14.3%):** Rapid renal loss (`-14.0 to -5.5 mL/min/yr`), with **121 out of 143 starting in Stage 1–2 (`G1/G2`)**—the exact "Silent Rapid Progressors" hospital rules miss.
   - Simulated **3 to 6 outpatient visits per patient** over a 2-year window (`730 days`) with realistic biological creatinine noise (`±2.2 mL/min`), AKI acute dips, drifting UACR, Blood Pressure, HbA1c, and BUN.
   - Generated **770 pharmacy claims** (`claims_medications.parquet`) across `NEPHROTOXIC_NSAID` (`191`), `RENAL_PROTECTIVE_RAAS` (`373`), and `RENAL_PROTECTIVE_SGLT2I` (`206`).
   - Output: **1,000 patients**, **4,471 longitudinal lab events**, **770 Rx claims**.

---

## 3. Clinical Ground-Truth Math (`lab_trend_agent.py` & `kfre_baseline.py`)
1. **Race-Free CKD-EPI 2021 (`lab_trend_agent.py`):**
   - `eGFR = 142 * min(Scr/κ, 1)^α * max(Scr/κ, 1)^(-1.200) * 0.9938^Age * [1.012 if female]`, where `κ = 0.7 (F) / 0.9 (M)` and `α = -0.241 (F) / -0.302 (M)`.
2. **Annualized Trajectory Slope (`Theil-Sen` Robust Regression):**
   - Uses `scipy.stats.theilslopes` when `>= 3` visits exist (resistant to single dehydration spikes), falling back to OLS for 2 visits.
   - **KDIGO 2024 Thresholds:** Normal aging (`-0.5 to -1.0`), Moderate Sustained Decline (`< -3.0`), **CRITICAL Rapid Progression (`< -5.0 mL/min/1.73m²/yr`)**.
3. **4-Variable KFRE Benchmark (`kfre_baseline.py`):**
   - Tangri et al. (*JAMA* 2016) equation using 4 static inputs (`Age, Sex, eGFR, UACR`) to predict 2-year (`S0 = 0.9832`) and 5-year (`S0 = 0.9365`) kidney failure probabilities.

---

## 4. How the 36 Features Were Built Without Data Leakage (`feature_pipeline.py`)
- **Zero-Leakage Temporal Holdout (`holdout_last_visit=True`):**
  - Every patient in our dataset has 3–6 visits. To prevent predicting the past from future labs, `feature_pipeline.py` computes all **36 input features strictly from visits `1 .. (N-1)`** (holding out the final visit!).
  - All simulation oracle columns (`target_annual_slope`, `phenotype_ground_truth`, `baseline_egfr`, `baseline_scr`, `baseline_uacr`) are **strictly excluded** from `FEATURE_COLUMNS` (enforced by automated unit tests).
- **36 Features Engineered Across 6 Groups:**
  1. *Demographics & Comorbidities (6):* `age`, `is_female`, `bmi`, `has_diabetes`, `has_hypertension`, `prior_aki`.
  2. *Longitudinal eGFR & Creatinine Velocity (8):* `egfr_first_obs`, `egfr_latest`, `egfr_total_change`, `egfr_slope_annualized` (Theil-Sen), `egfr_volatility_std`, `egfr_last_step_delta`, `scr_latest`, `scr_delta`.
  3. *Albuminuria Trajectory (4):* `uacr_latest`, `uacr_log_latest`, `uacr_slope_annualized`, `uacr_ratio_latest_to_first`.
  4. *Vitals & Metabolic Panel (10):* `sbp_latest`, `sbp_mean`, `sbp_max`, `dbp_mean`, `hba1c_latest`, `hba1c_mean`, `bun_latest`, `hemoglobin_latest`, `potassium_latest`, `sodium_latest`.
  5. *Observation Density (2):* `visit_count`, `observation_days`.
  6. *Pharmacy & KFRE Context (6):* `active_nsaid`, `active_raas`, `active_sglt2i`, `nsaid_without_raas`, `kfre_2yr_prob`, `kfre_5yr_prob`.

---

## 5. How XGBoost Was Trained, Cross-Validated & Benchmarked (`xgboost_risk.py`)
1. **Stratified Train/Holdout Split:** `800` training patients / `200` holdout test patients (`test_size=0.20`, `stratify=y`, `random_state=42`), maintaining exact `14.3%` rapid-progressor prevalence.
2. **Class Imbalance Handling:** Computed `scale_pos_weight = n_negative / n_positive` (`~6.02`) so the loss function weights minority rapid progressors properly instead of predicting all-negative.
3. **Model Architecture & Regularization (`config/model_config.yaml`):**
   - `XGBClassifier`: `n_estimators=180`, `max_depth=4` (prevents overfitting), `learning_rate=0.05`, `subsample=0.85`, `colsample_bytree=0.85`, `min_child_weight=3`, L1 `reg_alpha=0.5`, L2 `reg_lambda=1.5`, `eval_metric="aucpr"` (Precision-Recall AUC for imbalanced clinical detection).
   - Clinical screening probability threshold: `0.35` (optimizes early-stage recall for Nurse HIL triage).
4. **5-Fold Stratified Cross-Validation (on 800-patient training set):**
   - **CV ROC-AUC:** `0.9486 ± 0.0386` | **CV PR-AUC:** `0.8619 ± 0.0776`.
5. **Holdout Benchmark Results (200 patients — Exact Same Split):**

| Metric | 4-Variable KFRE (cutoff ≥3% 5-yr) | NephroPulse XGBoost (cutoff ≥0.35) | Improvement |
| :--- | :---: | :---: | :---: |
| **ROC-AUC** | `0.7193` | **`0.9605`** | `+0.2412` |
| **PR-AUC** | `0.2445` | **`0.8150`** | `+0.5705` |
| **Brier Score (Calibration)** | `0.1784` | **`0.0589`** | `-0.1195` |
| **Overall Recall** | `0.2069` (20.7%) | **`0.7931` (79.3%)** | `+58.6 pts` |
| **Early Stage (G1/G2) Recall** | **`0.0000` (0.0%)** | **`0.8182` (81.8%)** | **`+81.8 pts`** |

6. **MLflow Experiment Tracking (`registry.py`):** Logged parameters, CV/holdout metrics, lifts, and saved model artifacts (`models/artifacts/xgboost_ckd_model.joblib`, `benchmark_report.json`, `fairness_report.json`) to `sqlite:///mlflow.db`.

---

## 6. TreeSHAP Explainability & Demographic Fairness Audit (`explainability.py`)
1. **Top Global TreeSHAP Drivers (`mean |SHAP|`):**
   - `uacr_ratio_latest_to_first` (`0.9451`), `egfr_slope_annualized` (`0.9036`), `egfr_volatility_std` (`0.7600`), `observation_days` (`0.6641`), `egfr_total_change` (`0.5160`), `egfr_latest` (`0.3942`), `active_nsaid` (`0.3704`).
2. **Real Patient Walkthrough (`NP-PT-00077`):**
   - 53F whose eGFR falls `89.4 -> 85.5 -> 76.4 -> 67.4` (always above the `eGFR < 60` hospital EHR cutoff!).
   - Using only visits `1..3`, XGBoost predicts **`99.7%` rapid-progression risk**, driven by `egfr_slope_annualized = -10.61` (`+1.812` SHAP), `egfr_volatility_std = 5.42` (`+1.083` SHAP), and `egfr_total_change = -12.95` (`+0.633` SHAP), while `active_sglt2i = 1.0` shows as protective (`-0.092` SHAP).
3. **Subgroup Fairness Audit:**
   - **Sex:** Female (`ROC-AUC 0.9893`, `TPR 1.0000`) vs. Male (`ROC-AUC 0.9507`, `TPR 0.6471` -> TPR gap `0.3529`).
   - **Age:** `<50` (`TPR 0.7857`), `50–65` (`TPR 0.7143`), `>65` (`TPR 0.8750` -> TPR gap `0.1607`).
   - **Actionable Finding:** Male ranking (`ROC-AUC 0.951`) is strong, proving the gap is a threshold calibration issue—addressed in Week 3 via probability calibration & subgroup threshold tuning.

---

## 7. Automated Verification & Next Steps (Weeks 3 & 4)
- **Pytest Suite:** **`43 / 43` unit tests passing** across `test_lab_trend.py` (30), `test_synthetic_generator.py` (3), `test_kfre_and_features.py` (7), and `test_xgboost_and_shap.py` (3).
- **Week 3 (Dec 18):** Probability calibration, **LangGraph** agentic feature selection, **RAG over KDIGO 2024 guidelines**, **Kafka + PostgreSQL** lab stream, and **FastAPI HIL** endpoints.
- **Week 4 (Dec 24–31):** **React/TypeScript Nurse Approval Workbench** (Worklist, slope charts, SHAP waterfall panel, explicit Approve/Modify/Reject actions, audit trail) + **`TMP-AD-AD-5-002`** Architecture Document + Final Pitch.
