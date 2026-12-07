# NephroPulse (PredictMed) — Week 1 Mentor Connect Speaker Guide
**Team:** Team 6 — Fuego X | **Session:** Virtusa Jatayu Season 6 (Stage 2: Solution Building)  
**Date & Time:** Friday, Dec 4, 2026 · 3:00 PM – 4:00 PM IST (Indian Standard Time) (Slot #6, 10 Minutes)  
**Mentor:** Padmavathi Venugopal | **Meet Link:** `http://meet.google.com/zxg-okcd-ror`

---

## 1. Pre-Call Compliance Checklist (Before 2:55 PM)
- [ ] Every team member joins from a **laptop** with working video and audio.
- [ ] All Google Meet display names match **exact full registered names** (mandatory for attendance).
- [ ] Join **before 3:00 PM sharp** (teams must be present from the start; missing 2 sessions = disqualification).
- [ ] Open `docs/presentation/NephroPulse_Week1_MentorConnect.pptx` in PowerPoint.
- [ ] Open PowerShell in `C:\Users\sanja\OneDrive\Documents\nephropulse` with the two demo commands pre-tested.

---

## 2. What Virtusa & Padmavathi Expect Today (Week 1)
Since 4 other **PredictMed** teams present right before Fuego X, Padmavathi is looking for:
1. **Real Engineering Ownership:** Clean repository, audited data (catching the Kaggle `0.0 mg/dL` creatinine flaw), and passing tests—not just slides.
2. **Clinical Differentiation:** Catching **Stage 1–2 silent rapid progressors** via longitudinal slope velocity (`> 5 mL/min/1.73m²/yr`), where static `eGFR (estimated Glomerular Filtration Rate) < 60` EHR (Electronic Health Record) rules and 4-var KFRE (Kidney Failure Risk Equation) fail.
3. **HIL (Human-in-the-Loop) Safety:** Zero automated dispatches without explicit nurse sign-off.
4. **Honest Scope & Q&A (Questions and Answers):** Clear separation between Week 1 completed work and Weeks 2–4 ML (Machine Learning) / UI (User Interface) milestones, plus sharp mentor questions.

---

## 3. Word-for-Word Speaking Script (~6.5 Min Talk + 3.5 Min Q&A)

### SLIDE 1 — Title (0:00 – 0:30)
> "Good afternoon Padmavathi ma'am and everyone. We are **Team 6 — Fuego X**, presenting **NephroPulse**, our Stage 2 solution for **PredictMed (Use Case 2)**.
>
> NephroPulse is an event-driven, agentic early-warning system and Nurse **HIL (Human-in-the-Loop)** workbench for **CKD (Chronic Kidney Disease)**. Our core goal is to catch **Stage 1 and Stage 2 silent rapid progressors** before irreversible kidney damage happens."

### SLIDE 2 — Why Current CKD Tools Miss Early Decline (0:30 – 1:45)
> "If you look at how clinics monitor **CKD (Chronic Kidney Disease)** today—standard **EHR (Electronic Health Record)** alerts and even the clinical 4-variable **KFRE (Kidney Failure Risk Equation)** baseline—they have three major gaps:
> 1. **Late detection:** Standard alerts wait until **eGFR (estimated Glomerular Filtration Rate)** drops below **60**, by which point nearly half of kidney function is already lost.
> 2. **Static snapshots:** They evaluate one lab report at a time and ignore longitudinal velocity, **UACR (Urine Albumin-to-Creatinine Ratio)**, and medications like nephrotoxic **NSAIDs (Non-Steroidal Anti-Inflammatory Drugs)** or protective **SGLT2i (Sodium-Glucose Cotransporter-2 Inhibitors)** and **ACEi (Angiotensin-Converting Enzyme Inhibitors)**.
> 3. **Alert fatigue:** Binary alerts give no individualized explanation.
>
> NephroPulse flips this. For example, look at patient **`NP-PT-00077`** in our bottom banner: her **eGFR (estimated Glomerular Filtration Rate)** dropped from **89.4 to 67.4** with a **Scr (Serum Creatinine)** of **1.00 mg/dL**. Because 67.4 is still above 60, standard **EHR (Electronic Health Record)** rules stay completely silent. NephroPulse computes her trajectory slope at **-11.49 mL/min/year**—more than double the **KDIGO (Kidney Disease: Improving Global Outcomes)** threshold—and catches her early."

### SLIDE 3 — How NephroPulse Works (1:45 – 3:00)
> "Here is our Stage 2 five-step architecture:
> 1. **Ingest:** Real-time lab events stream through **Kafka (Distributed Event Streaming Platform)** into **PostgreSQL (Relational Database)** alongside **Rx (Prescription / Pharmacy)** claims. In our Architecture Document **`TMP-AD-AD-5-002` (Virtusa Architecture Document Template)**, we map **Apache Iceberg (Open Lakehouse Table Format)** and **Apache Airflow (Workflow Orchestrator)** as the enterprise production target, while keeping Kafka and PostgreSQL lean locally for reliable demos.
> 2. **Lab-Trend Agent:** Computes race-free **CKD-EPI 2021 (Chronic Kidney Disease Epidemiology Collaboration 2021 Equation)** **eGFR (estimated Glomerular Filtration Rate)** and runs **Theil-Sen (Non-Parametric Robust Median Slope Regression)** to flag rapid progressors losing more than **5 mL/min/1.73m² per year** per **KDIGO 2024 (Kidney Disease: Improving Global Outcomes 2024 Guidelines)**.
> 3. **ML (Machine Learning) Engine:** **LangGraph (Stateful Multi-Agent Orchestration Framework)** handles dynamic feature selection, feeding an **XGBoost (eXtreme Gradient Boosting)** risk model that we will benchmark directly against the 4-variable **KFRE (Kidney Failure Risk Equation)** baseline in **MLflow (Machine Learning Experiment Tracking Platform)** next week.
> 4. **Guardrails:** **TreeSHAP (Tree SHapley Additive exPlanations)** explains patient-level drivers alongside fairness checks and deterministic **KDIGO (Kidney Disease: Improving Global Outcomes)** rules—**LLMs (Large Language Models)** never alter clinical scores.
> 5. **Nurse HIL (Human-in-the-Loop) Workbench:** **FastAPI (Python Web API Framework)** and **React (TypeScript Frontend UI Library)** where **zero actions are sent** without explicit nurse approval and a tamper-evident audit log."

### SLIDE 4 — Week 1 Complete: Clinical Engine & Cohort Audit (3:00 – 4:30)
> "For Week 1, we focused on getting the clinical math and data engineering 100% right before training **ML (Machine Learning)** models:
> - When we audited our **4,800-patient Kaggle CKD (Chronic Kidney Disease) seed**, we caught a critical clinical bug: **all 3,615 healthy rows had Serum Creatinine set to `0.0 mg/dL`**, which is biologically impossible.
> - Instead of training on corrupted data, we mathematically inverted the **CKD-EPI 2021 (Chronic Kidney Disease Epidemiology Collaboration)** equation to restore continuous physiological creatinine values (`0.71 mg/dL` healthy mean), and projected **1,000 patients across 4,471 longitudinal visits and 770 Rx (Prescription / Pharmacy) claims**.
> - On the left is a real patient from that dataset, **`NP-PT-00077`**: you can see her **eGFR (estimated Glomerular Filtration Rate)** curve stays entirely above the red `eGFR < 60` hospital line, yet our Lab-Trend Agent flags the `-11.49` slope immediately.
> - Right now, all **33 out of 33** **pytest (Python Testing Framework)** unit tests are passing."

### LIVE TERMINAL DEMO — PowerShell (4:30 – 5:45)
*(Switch screen to PowerShell in `C:\Users\sanja\OneDrive\Documents\nephropulse`)*

Command 1:
```powershell
python -m pytest tests/unit -v
```
> "Here are our 33 clinical and pipeline unit tests—**CKD-EPI 2021 (Chronic Kidney Disease Epidemiology Collaboration)** reference vectors, **KDIGO (Kidney Disease: Improving Global Outcomes)** G/A (GFR/Albuminuria) stage boundaries, rapid progression slopes, and dataset bounds—all 33 passing."

Command 2:
```powershell
python -c "import pandas as pd; from src.agents.lab_trend_agent import assess_patient_trend; pts = pd.read_parquet('data/raw/patients.parquet'); labs = pd.read_parquet('data/raw/longitudinal_labs.parquet'); p = pts[pts['patient_id']=='NP-PT-00077'].iloc[0]; p_labs = labs[labs['patient_id']=='NP-PT-00077'][['measurement_date','serum_creatinine','uacr']].to_dict('records'); print(assess_patient_trend('NP-PT-00077', int(p['age']), bool(p['is_female']), p_labs).model_dump_json(indent=2))"
```
> "When we pass patient **`NP-PT-00077`**'s 4 lab visits into `assess_patient_trend`, it returns the structured **Pydantic (Python Data Validation Schema)** report: **Theil-Sen** annualized slope `-11.49`, **KDIGO** stage **`G2 / A2` (GFR Stage 2 / Albuminuria Stage 2)**, and **`CRITICAL KDIGO ALERT`**."

### SLIDE 5 — Roadmap & Questions for Mentor (5:45 – 6:30)
*(Switch back to Slide 5)*
> "To wrap up, here is our weekly demo cadence matching your schedule:
> - **Today (Dec 4 — Week 1):** Clinical engine, Kaggle audit, and longitudinal cohort complete.
> - **Dec 11 (Week 2):** 4-variable **KFRE (Kidney Failure Risk Equation)** baseline vs. **XGBoost (eXtreme Gradient Boosting)**, **MLflow (Machine Learning Experiment Tracking)**, and **TreeSHAP (Tree SHapley Additive exPlanations)** fairness checks.
> - **Dec 18 (Week 3):** **Kafka** lab stream, **PostgreSQL**, **LangGraph** agent loop, and **FastAPI** **HIL (Human-in-the-Loop)** **API (Application Programming Interface)** endpoints.
> - **Dec 24 (Week 4):** **React** Nurse Approval Workbench, audit log, and final **`TMP-AD-AD-5-002` (Architecture Document)**.
>
> Before we open for feedback, ma'am, we had two quick questions to align with Virtusa's expectations..." *(Read Questions 1 and 2 from Slide 5.)*

---

## 4. Likely Mentor Q&A (Questions and Answers) Cheat Sheet

| Mentor Question | Exact Answer to Give |
| :--- | :--- |
| **Why generate longitudinal visits instead of using Kaggle directly?** | Public Kaggle **CKD (Chronic Kidney Disease)** datasets are single-row static snapshots with no visit dates, so you cannot compute **eGFR (estimated Glomerular Filtration Rate)** slopes or simulate a **Kafka** lab stream. We used the 4,800-patient Kaggle dataset as our baseline empirical anchor—after fixing its `0.0 mg/dL` creatinine flaw—and projected 2-year longitudinal trajectories on top of it. |
| **What is your ML (Machine Learning) accuracy / ROC-AUC (Receiver Operating Characteristic Area Under the Curve) right now?** | In Week 1 we deliberately locked down clinical ground truth first—validating **CKD-EPI 2021**, **KDIGO** staging, and clean longitudinal data with 33 unit tests. Next week (for Dec 11), we train **XGBoost (eXtreme Gradient Boosting)** and benchmark **PR-AUC (Precision-Recall Area Under the Curve)** and calibration directly against the 4-variable **KFRE (Kidney Failure Risk Equation)** formula in **MLflow**. |
| **Why use LangGraph instead of simple if-else Python?** | All clinical math stays 100% deterministic in Python so an **LLM (Large Language Model)** can never hallucinate numbers. **LangGraph (Stateful Multi-Agent Framework)** orchestrates the multi-step workflow: dynamic feature selection based on available labs/medications, routing to the risk model, and enforcing **KDIGO** guardrails before queuing for nurse **HIL (Human-in-the-Loop)** approval. |
| **Why mention Apache Iceberg / Airflow if not running locally?** | For enterprise production scale in **`TMP-AD-AD-5-002` (Architecture Document)**, **Apache Iceberg** handles **ACID (Atomicity, Consistency, Isolation, Durability)** time-travel on petabyte **EHR (Electronic Health Record)** tables and **Airflow** schedules **ETL (Extract, Transform, Load)** claims pipelines. Running **Kafka + PostgreSQL** locally keeps our Stage 2 **POC (Proof of Concept)** lean, containerizable, and 100% reliable during live demos. |
