# NephroPulse (PredictMed) — Week 2 Mentor Connect Speaker Script
**Team:** Team 6 — Fuego X | **Date:** Friday, Dec 11, 2026 · 3:00–4:00 PM IST (Slot #6, 10 Min)  
**Deck:** `docs/presentation/NephroPulse_Week2_MentorConnect.pptx` (6 Slides)

---

## Word-for-Word Speaking Script (~6.5 Min Talk + Demo, 3.5 Min Q&A)

### SLIDE 1 — Title (0:00 – 0:25)
> "Good afternoon Padmavathi ma'am and everyone. We are **Team 6 — Fuego X**, presenting our **Week 2 progress on NephroPulse** for **PredictMed (Use Case 2)**.
>
> Last week we built the clinical engine and audited longitudinal cohort. This week, we completed our **4-variable KFRE baseline**, engineered **36 leak-free longitudinal features**, trained our **XGBoost risk model** tracked in **MLflow**, and added **TreeSHAP explainability** and a **demographic fairness audit**."

### SLIDE 2 — What We Built Till Now (0:25 – 1:30)
> "Here is the end-to-end pipeline we have working today across Weeks 1 and 2:
> 1. **Clinical Ground Truth:** Race-free **CKD-EPI 2021**, **KDIGO 2024** staging, and **Theil-Sen** annualized slopes flagging rapid decline greater than **5 mL/min per year**.
> 2. **Audited Cohort:** After fixing the 3,615 `0.0 mg/dL` creatinine rows in the Kaggle seed, we generated **1,000 patients**, **4,471 longitudinal lab visits**, and **770 pharmacy claims**.
> 3. **KFRE & Feature Engineering:** We implemented Tangri's **4-variable KFRE** baseline and built **36 longitudinal features**—strictly holding out each patient's final visit so there is **zero target leakage** from future outcomes.
> 4. **XGBoost, MLflow & SHAP:** We trained XGBoost with 5-fold stratified cross-validation, logged all runs in **MLflow**, and wired **TreeSHAP** and subgroup fairness checks."

### SLIDE 3 — Week 2 Result: XGBoost vs. 4-Variable KFRE (1:30 – 2:45)
> "This benchmark chart on the left proves our core thesis on the exact same **200-patient holdout split**:
> * Static **4-variable KFRE** achieved **0.719 ROC-AUC**, **0.244 PR-AUC**, and **0.0% recall** on **Stage 1 and Stage 2 rapid progressors**—because KFRE was only built for late Stage 3–5 patients.
> * **NephroPulse XGBoost** achieved **0.961 ROC-AUC**, **0.815 PR-AUC**, cut Brier calibration error from **0.178 down to 0.059**, and caught **81.8% of early Stage 1–2 rapid progressors**—an **81.8-point recall lift**.
> * Our 5-fold cross-validation ROC-AUC is **0.949 ± 0.039**, and every metric and model artifact is logged in **MLflow**."

### SLIDE 4 — TreeSHAP Explainability & Fairness Audit (2:45 – 4:00)
> "On the left are the top global **TreeSHAP** risk drivers. Notice they match real nephrology: **UACR growth ratio**, **eGFR annualized slope**, **eGFR volatility**, **total eGFR drop**, and **active nephrotoxic NSAIDs** are the top predictors—not static snapshots.
>
> On the right is our **Sex and Age fairness audit** at screening threshold `0.35`. We want to highlight an honest audit finding: while **Male ROC-AUC is very strong at 0.951** (vs. **0.989** for Females), Male recall at threshold `0.35` is **0.647** vs. **1.000** for Females—a TPR gap of **0.353**. That proves why fairness auditing is essential: in Week 3 we will apply probability calibration and subgroup threshold tuning to close that gap."

### SLIDE 5 & LIVE DEMO — Verified Codebase Proof (4:00 – 5:30)
> "Today we have **43 out of 43** unit tests passing, **36** leak-free features, and all artifacts persisted. Let me quickly show this running live."

*(Switch to Browser / PowerShell)*:
1. Show **MLflow UI** (`http://127.0.0.1:5000`) -> click run `xgboost-vs-4var-kfre` showing KFRE vs. XGBoost metrics & artifacts.
2. Run `python -m pytest tests/unit -v` -> **`43 passed`**.
3. Run the live **SHAP explanation** for silent progressor **`NP-PT-00077`**:
   > "For patient **`NP-PT-00077`**, using only her first 3 visits before the final visit, XGBoost predicts **99.7% rapid-progression risk**, and TreeSHAP explains exactly why: **annualized eGFR slope (-10.61)**, **volatility (5.42)**, and **total drop (-12.95)**—while her **active SGLT2 inhibitor** shows up as a protective factor."

### SLIDE 6 — What We Are Going to Do Next (Weeks 3 & 4) (5:30 – 6:30)
> "Looking ahead to our final two weeks before December 31:
> * **Next Week (Dec 18 — Week 3):** We connect the ML model into our agentic & backend layer—building the **LangGraph** dynamic feature & triage workflow, **RAG over KDIGO 2024 guidelines** for cited clinical actions, **Kafka + PostgreSQL** lab ingestion, and **FastAPI Human-in-the-Loop (HIL)** endpoints with probability calibration for that Male recall gap.
> * **Final Week (Dec 24–31 — Week 4):** We build the **React + TypeScript Nurse Approval Workbench** (Worklist, slope charts, SHAP panel, Approve/Modify/Reject actions, and tamper-evident audit log) and finalize Architecture Document **`TMP-AD-AD-5-002`** and our 20-minute Final Pitch.
>
> Before we wrap up, ma'am, we have two quick questions for your guidance..." *(Read the 2 questions on Slide 6.)*

---

## Rapid-Fire Q&A Cheat Sheet (If Padmavathi Asks)

1. **"How did you prevent data leakage when XGBoost got 0.961 ROC-AUC?"**
   > *"In `feature_pipeline.py`, `holdout_last_visit=True` builds all 36 features strictly from visits `1 .. (N-1)` and strictly excludes all simulation oracle columns (`target_annual_slope`, `phenotype_ground_truth`, `baseline_*`). That is also verified by automated unit tests."*
2. **"Why did 4-var KFRE score 0.0% early-stage recall?"**
   > *"Tangri's 4-var KFRE predicts 5-year end-stage kidney failure (`>= 3%` cutoff) for Stage 3–5 patients. When an early Stage 1–2 patient still has eGFR 70–90, KFRE naturally outputs `< 1%` risk—even if they are losing 11 mL/min per year."*
3. **"Why is there a Sex TPR gap if Male ROC-AUC is 0.951?"**
   > *"A `0.951` ROC-AUC means the model ranks Male progressors accurately, so it is a threshold/calibration issue rather than ranking failure. In Week 3 we will add isotonic/Platt probability calibration and tune the screening cutoff so both Sexes achieve high recall."*
