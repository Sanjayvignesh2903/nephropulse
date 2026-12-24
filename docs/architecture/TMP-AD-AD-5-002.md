# Architecture Document: NephroPulse (`TMP-AD-AD-5-002`)
**Virtusa Jatayu Season 6 — Stage 2: Solution Building (HIL Use Case 2: PredictMed)**  
**Team:** Team 6 — Fuego X | **Project:** NephroPulse (Event-Driven Agentic CKD Early Warning & Nurse HIL Workbench)  
**Version:** 1.0 | **Date:** December 2026

---

## 1. Executive Summary & Clinical Objective
**NephroPulse** detects **Stage 1 and Stage 2 "Silent Rapid Progressors"** of Chronic Kidney Disease (CKD) before irreversible nephron loss occurs. Conventional Electronic Health Record (EHR) rules and the static 4-variable Kidney Failure Risk Equation (**KFRE**) wait until **eGFR falls below 60 mL/min/1.73m²** or evaluate single-point snapshots. NephroPulse continuously evaluates longitudinal trajectories, medication exposure, and metabolic labs via an event-driven agentic architecture governed by strict **Human-in-the-Loop (HIL)** clinical guardrails.

---

## 2. Logical Architecture Overview

```mermaid
flowchart TB
    subgraph Ingestion ["1. Event & Batch Ingestion"]
        HL7["HL7/FHIR Lab Stream<br/>(Apache Kafka)"]
        RX["Pharmacy & ICD-10 Claims<br/>(Batch ETL)"]
    end

    subgraph Storage ["2. Persistence & Lakehouse"]
        PG["PostgreSQL<br/>(HIL State & Audit Log)"]
        ICE["Target Prod: Apache Iceberg + Airflow<br/>(ACID Time-Travel & Orchestration)"]
    end

    subgraph Agents ["3. Deterministic Clinical & Agentic Layer"]
        LT["Lab-Trend Agent<br/>(CKD-EPI 2021 + Theil-Sen Slope + AKI Spike)"]
        LG["LangGraph Orchestrator<br/>(Dynamic Feature Selection)"]
        RAG["KDIGO 2024 RAG + Guardrails<br/>(Citations + Hyperkalemia/NSAID Rules)"]
    end

    subgraph ML ["4. ML Risk & Explainability Layer"]
        XGB["Calibrated XGBoost<br/>(vs. 4-Var KFRE Benchmark)"]
        SHAP["TreeSHAP + Fairness Audit<br/>(MLflow Registry)"]
    end

    subgraph HIL ["5. Nurse HIL Workbench"]
        API["FastAPI REST Layer"]
        UI["React + TypeScript Dashboard<br/>(Worklist, Slope Chart, SHAP, Approval Center)"]
    end

    HL7 --> LT
    RX --> PG
    LT --> LG
    LG --> XGB
    XGB --> SHAP
    SHAP --> RAG
    RAG --> PG
    PG --> API
    API --> UI
    UI -- "Explicit Nurse Sign-Off" --> PG
```

---

## 3. POC vs. Enterprise Production Target Mapping

| Layer | Local Stage 2 POC Implementation | Enterprise Production Target (`TMP-AD-AD-5-002`) | Rationale |
| :--- | :--- | :--- | :--- |
| **Streaming Bus** | `src/ingestion/kafka_producer.py` + Docker Kafka / HTTP Bridge | Confluent / Managed **Apache Kafka** (HL7 v2 / FHIR Observation topics) | Ensures zero-failure live demos while preserving exact event schemas |
| **Analytical Lakehouse** | Parquet snapshots (`PyArrow`) + cleaned 4,800-patient seed | **Apache Iceberg** on S3/ADLS with ACID time-travel & schema evolution | Enables longitudinal feature replay & regulatory auditability |
| **Batch Orchestration** | Python ETL (`clean_kaggle_seed.py`, `feature_pipeline.py`) | **Apache Airflow** DAGs for nightly ICD-10/CPT claims & Rx reconciliation | Separates real-time lab triggers from periodic claims ingestion |
| **Operational DB** | SQLAlchemy 2.0 (**SQLite** default / **PostgreSQL** via `DATABASE_URL`) | Multi-AZ **PostgreSQL** with row-level security & immutable audit tables | Guarantees ACID transitions on `PENDING_REVIEW -> APPROVED/OVERRIDDEN/REJECTED` |
| **ML & Registry** | Calibrated **XGBoost** + **4-Var KFRE** + **MLflow** (`sqlite:///mlflow.db`) | MLflow Model Registry with automated drift & subgroup fairness gates | Reproducible experimentation and clinical calibration monitoring |

---

## 4. Clinical & Algorithmic Specifications

1. **Race-Free eGFR (`src/agents/lab_trend_agent.py`):**
   - Implements CKD-EPI 2021 (Inker et al., *NEJM* 2021) without race adjustment factors.
   - Detects acute Serum Creatinine spikes ($\ge +0.3\text{ mg/dL}$ or $\ge 1.5\times$ prior reading) as suspected Acute Kidney Injury (**AKI**) signals.
2. **Longitudinal Velocity (`Theil-Sen` Regression):**
   - Computes annualized eGFR slope across chronological visits ($\ge 3$ points via `scipy.stats.theilslopes`), resisting dehydration/outlier noise.
   - Flags KDIGO 2024 Rapid Progression at decline **$> 5.0\text{ mL/min/1.73m}^2/\text{year}$**.
3. **Zero-Leakage Feature Engineering (`src/models/feature_pipeline.py`):**
   - Engineers **36 longitudinal, vital, metabolic, medication, and KFRE features** strictly from pre-outcome visits `1..(N-1)` (`holdout_last_visit=True`), excluding all simulation oracle fields.
4. **Calibrated ML vs. 4-Var KFRE Benchmark (`src/models/xgboost_risk.py`):**
   - **4-Var KFRE (Tangri et al.):** `ROC-AUC = 0.7193`, `PR-AUC = 0.2445`, `Early Stage (G1/G2) Recall = 0.0%`.
   - **NephroPulse Calibrated XGBoost (`CalibratedClassifierCV`):** `ROC-AUC = 0.9659`, `PR-AUC = 0.8334`, **`Early Stage (G1/G2) Recall = 77.3%`** (`5-Fold CV ROC-AUC = 0.9486 ± 0.0386`).
5. **KDIGO 2024 RAG & Deterministic Safety Guardrails (`src/agents/clinical_guardrail_agent.py`):**
   - Offline-safe TF-IDF RAG over curated **KDIGO 2024** guidelines attaches citations (`KDIGO-2024-§1.3`, `§3.2`, `§3.4`, `§3.5`, `§3.6`, `§3.7`, `§4.1`, `§5.1`).
   - Deterministic drug-lab safety rules: **Hyperkalemia ($K^+ \ge 5.2\text{ mEq/L}$) or AKI spikes automatically block ACEi/ARB initiation recommendations**, and active **NSAIDs** trigger `CRITICAL` alerts.
   - LLMs/RAG never calculate or modify numerical risk scores.

---

## 5. Human-in-the-Loop (HIL) Security & Governance
- **No Unapproved Automated Orders:** Every action enters `clinical_actions` strictly with `status = "PENDING_REVIEW"` and `hil_approval_required = True`.
- **Mandatory Justification on Overrides/Rejections:** `NurseDecisionRequest` enforces non-empty `override_reason` or clinical notes whenever a nurse selects `OVERRIDDEN` or `REJECTED`.
- **Immutable Audit Trail (`audit_logs`):** Every nurse decision appends an immutable record capturing `action_id`, `patient_id`, `previous_status -> new_status`, `actor_nurse_id`, `override_reason`, `notes`, and UTC `timestamp`.

---

## 6. Verification & Quality Assurance
- **Automated Test Suite (`pytest`):** **54 / 54 tests passing** across:
  - Clinical math & KDIGO boundaries (`tests/unit/test_lab_trend.py` — 30 tests)
  - Cohort schema & physiological bounds (`tests/unit/test_synthetic_generator.py` — 3 tests)
  - 4-Var KFRE & zero-leakage assertions (`tests/unit/test_kfre_and_features.py` — 7 tests)
  - XGBoost vs. KFRE lift, TreeSHAP & fairness (`tests/unit/test_xgboost_and_shap.py` — 3 tests)
  - KDIGO RAG, hyperkalemia/AKI safety & LangGraph triage (`tests/unit/test_agents_and_rag.py` — 5 tests)
  - FastAPI HIL endpoints, medication persistence & audit trail (`tests/integration/test_hil_api.py` — 6 tests)
