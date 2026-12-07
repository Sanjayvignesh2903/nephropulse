# NephroPulse (formerly PredictMed)

**Event-Driven Agentic Early Warning & Nurse Human-in-the-Loop (HIL) Workbench for Chronic Kidney Disease (CKD)**  
**Virtusa Jatayu Season 6 — Stage 2: Solution Building (Use Case 2)** · **Team 6 — Fuego X**

---

## 1. Project Overview

Standard hospital Electronic Health Record (EHR) alerts and static calculators like the 4-variable **Kidney Failure Risk Equation (KFRE)** typically trigger only after **eGFR drops below 60 mL/min/1.73m²** (Stage 3–5), by which time roughly half of kidney function is already lost.

**NephroPulse** shifts CKD detection upstream into **Stage 1 and Stage 2** by tracking longitudinal lab trajectories, medication exposure, and comorbidities in an event-driven architecture:

* **Catches "Silent Rapid Progressors":** Computes longitudinal **eGFR** and **UACR** slopes using robust **Theil-Sen** regression, flagging patients losing **> 5.0 mL/min/1.73m²/year** per **KDIGO 2024** guidelines—even when their latest eGFR is still above 60.
* **Race-Free Clinical Math:** Implements the **CKD-EPI 2021** race-free equation (Inker et al., *NEJM* 2021) deterministically in Python so an LLM never computes or alters clinical numbers.
* **Clinically Audited Data Pipeline:** Identified and repaired a biological flaw in the 4,800-patient raw Kaggle CKD seed (`Testing_CKD_dataset.csv`), where all 3,615 healthy records contained `Serum_Creatinine = 0.0 mg/dL`, by inverting CKD-EPI 2021 to restore physiological creatinine values (`0.71 mg/dL` healthy mean) before generating a **1,000-patient / 4,471-visit** longitudinal cohort with **770** pharmacy claims.
* **Explainable & Grounded AI:** Benchmarks an **XGBoost** time-to-event risk model against the **4-variable KFRE** baseline in **MLflow**, explains individual drivers with **TreeSHAP** + fairness audits, and grounds clinical rationales via **RAG** over **KDIGO 2024** guidelines.
* **Strict Human-in-the-Loop (HIL) Governance:** Zero automated clinical actions are dispatched without explicit nurse review (`PENDING_REVIEW -> APPROVED | OVERRIDDEN | REJECTED`) and a tamper-evident audit log.

---

## 2. System Architecture

```mermaid
flowchart LR
    A["Kafka Lab Stream +<br/>PostgreSQL + Rx Claims"] --> B["Lab-Trend Agent<br/>(CKD-EPI 2021 & Theil-Sen Slope)"]
    B --> C["LangGraph Agent<br/>(Dynamic Feature Selection)"]
    C --> D["XGBoost Risk Engine<br/>(vs. 4-Var KFRE + MLflow)"]
    D --> E["TreeSHAP + KDIGO RAG<br/>(Guardrails & Citations)"]
    E --> F["Nurse HIL Workbench<br/>(FastAPI + React Approval Center)"]
```

*(Note: **Apache Iceberg** and **Apache Airflow** are documented in Architecture Document `TMP-AD-AD-5-002` as the enterprise production target, while **Kafka (Docker) + PostgreSQL + Python batch claims** run locally for lean, reliable live demos.)*

---

## 3. Tech Stack

### Core Clinical, Data & ML Stack

| Layer | Technology | Role in NephroPulse | Status |
| :--- | :--- | :--- | :--- |
| **Language & Validation** | Python 3.15, Pydantic v2, PyYAML | Deterministic clinical math, typed schemas, KDIGO config | Implemented |
| **Clinical & Math Engine** | NumPy, Pandas, SciPy (`theilslopes`), Scikit-learn | CKD-EPI 2021 eGFR, KDIGO G/A staging, Theil-Sen slope regression | Implemented |
| **Data Storage & Formats** | PyArrow (Parquet), CSV | Fast columnar storage for longitudinal cohorts & claims | Implemented |
| **Testing & QA** | Pytest | 33/33 clinical boundary & cohort verification unit tests | Implemented |
| **Deck & Reporting** | Matplotlib, python-pptx, ReportLab | Trajectory visualizations, mentor decks, PDF speaker guides | Implemented |
| **Risk Modeling & Tracking** | **XGBoost**, **MLflow**, **4-Var KFRE** | Time-to-event risk model benchmarked vs. Tangri 4-var KFRE | Planned (Week 2) |
| **Explainability & Fairness** | **SHAP (`TreeSHAP`)** | Patient-level waterfall risk attributions & subgroup fairness checks | Planned (Week 2) |

### Agentic, Streaming & HIL Application Stack

| Layer | Technology | Role in NephroPulse | Status |
| :--- | :--- | :--- | :--- |
| **Agent Orchestration & RAG** | **LangGraph**, Vector Store (KDIGO 2024 RAG) | Feature selection, guideline retrieval & deterministic guardrails | Planned (Week 3) |
| **Streaming & Persistence** | **Apache Kafka** (Docker), **PostgreSQL** | Real-time HL7/FHIR lab event ingestion & HIL state persistence | Planned (Week 3) |
| **Backend API** | **FastAPI**, Uvicorn, SQLAlchemy 2.0 | Ranked triage worklist, approval endpoints & tamper-evident audit log | Planned (Week 3) |
| **Frontend HIL Dashboard** | **React 18**, **TypeScript**, Vite, TailwindCSS, Recharts | Nurse Worklist, eGFR/UACR slope charts, SHAP panel & Approval Center | Planned (Week 4) |
| **Production Target (Docs)** | **Apache Iceberg**, **Apache Airflow** | Enterprise lakehouse & scheduled claims ETL in `TMP-AD-AD-5-002` | Architecture Doc |

---

## 4. Repository Structure

```text
nephropulse/
├── config/
│   └── kdigo_guidelines.yaml          # KDIGO 2024 rapid progression (>5 mL/min/yr), G1–G5 & A1–A3 stages
├── data/
│   ├── seeds/                         # Raw Kaggle seed + clinically restored seed (Parquet/CSV)
│   ├── raw/                           # Generated longitudinal patients, labs & Rx claims (gitignored)
│   └── processed/                     # Feature matrices & snapshots (gitignored)
├── docs/
│   ├── architecture/                  # Architecture Document (TMP-AD-AD-5-002) & diagrams
│   └── presentation/                  # Mentor Connect decks, trajectory charts & speaker guides
├── src/
│   ├── agents/
│   │   └── lab_trend_agent.py         # CKD-EPI 2021 calculator, KDIGO staging & Theil-Sen slope engine
│   ├── ingestion/
│   │   ├── clean_kaggle_seed.py       # Audits & restores physiological creatinine via inverse CKD-EPI 2021
│   │   └── synthetic_generator.py     # Generates 1,000-patient longitudinal labs & pharmacy claims
│   ├── models/                        # KFRE baseline, XGBoost risk model, SHAP & MLflow (Week 2)
│   └── backend/                       # FastAPI HIL REST/WebSocket API & DB layer (Week 3)
├── tests/
│   └── unit/
│       ├── test_lab_trend.py          # 30 tests: NEJM CKD-EPI vectors, KDIGO boundaries, slopes
│       └── test_synthetic_generator.py# 3 tests: schema, clinical bounds & cohort slope validation
├── .gitignore
├── requirements.txt
└── README.md
```

---

## 5. Quickstart (Windows PowerShell)

```powershell
# 1. Install dependencies
python -m pip install -r requirements.txt pyarrow

# 2. Audit & clean the raw Kaggle CKD seed (restores physiological Serum Creatinine)
python -m src.ingestion.clean_kaggle_seed

# 3. Generate the 1,000-patient longitudinal cohort (4,471 lab visits, 770 Rx claims)
python -m src.ingestion.synthetic_generator

# 4. Run all unit tests (33/33 passing)
python -m pytest tests/unit -v
```

### Live Demo Check (Detecting a Stage 2 Silent Rapid Progressor)

```powershell
python -c "import pandas as pd; from src.agents.lab_trend_agent import assess_patient_trend; pts = pd.read_parquet('data/raw/patients.parquet'); labs = pd.read_parquet('data/raw/longitudinal_labs.parquet'); p = pts[pts['patient_id']=='NP-PT-00077'].iloc[0]; p_labs = labs[labs['patient_id']=='NP-PT-00077'][['measurement_date','serum_creatinine','uacr']].to_dict('records'); print(assess_patient_trend('NP-PT-00077', int(p['age']), bool(p['is_female']), p_labs).model_dump_json(indent=2))"
```

---

## 6. Stage 2 Weekly Delivery Roadmap

- **Week 1 (Dec 4 — Complete):** Race-free CKD-EPI 2021 & Theil-Sen Lab-Trend Agent, Kaggle clinical data repair, 1,000-patient longitudinal cohort generator, and 33 passing unit tests.
- **Week 2 (Dec 11):** Tangri 4-variable KFRE baseline vs. XGBoost time-to-event risk model, MLflow experiment tracking, TreeSHAP attributions, and demographic fairness checks.
- **Week 3 (Dec 18):** Dockerized Kafka lab stream + PostgreSQL, LangGraph feature selection & KDIGO RAG guardrails, and FastAPI HIL endpoints.
- **Week 4 (Dec 24 – Dec 31):** React/TypeScript Nurse HIL Workbench, tamper-evident audit log, `TMP-AD-AD-5-002` Architecture Document, and Final Pitch Deck.
