# NephroPulse — System Architecture Document

**PredictMed · Virtusa Jatayu Season 6**

---

## 1. Document Control & Executive Summary

| Field | Value |
|---|---|
| **Document Title** | NephroPulse (PredictMed) — System Architecture Document |
| **Use Case** | PredictMed — Chronic Kidney Disease (CKD) Early Warning & Clinical Governance |
| **Team Name** | FUEGO X |
| **Team Leader** | Rithik Roshan S |
| **Team Members** | Sanjay Vignesh R, Aishwarya B |
| **GitHub Repository** | https://github.com/Sanjayvignesh2903/nephropulse |
| **Live Frontend (Vercel)** | https://nephropulse.vercel.app/ |
| **Live Backend (Render)** | `https://nephropulse-api.onrender.com` |

### 1.1 Clinical Problem Statement
Standard hospital Electronic Health Record (EHR) alerting rules and the static 4-variable Kidney Failure Risk Equation (KFRE) suffer from three operational blind spots:
1. **Late Detection:** Rule-based alerts wait until **eGFR falls below `60 mL/min/1.73m²`**, after roughly half of functional nephron reserve may already be lost.
2. **Static Snapshots:** Single-visit thresholds ignore **longitudinal trajectory velocity**, urine albumin-to-creatinine ratio (**UACR**) trends, acute creatinine spikes, and nephrotoxic or protective medication exposure (NSAIDs, RAAS blockade, SGLT2 inhibitors).
3. **Alert Fatigue & Lack of Governance:** Uncontextualized threshold alerts overwhelm clinicians without clear driver attribution, KDIGO guideline citations, or auditable sign-off workflows.

Consequently, **Stage 1–2 silent rapid progressors**—patients whose eGFR remains `>= 60 mL/min/1.73m²` yet declines faster than **`5.0 mL/min/1.73m²/year`**—go undetected (0.0% early-stage recall by the 4-variable KFRE holdout baseline in our benchmark).

### 1.2 Solution Overview
**NephroPulse** is a full-stack, event-driven clinical early-warning and multi-clinician governance platform that:
- Computes race-free **CKD-EPI 2021 eGFR** and robust **Theil-Sen annualized eGFR slopes** across repeated lab visits.
- Scores longitudinal progression risk using a **sigmoid-calibrated XGBoost model** trained on 36 leak-free features (`ROC-AUC: 0.9659`, `PR-AUC: 0.8334`, `Early-Stage Recall: 77.27%` vs. KFRE `0.0%`).
- Explains every patient score via local **TreeSHAP driver attribution** paired with offline-safe TF-IDF retrieval of **KDIGO 2024 guideline excerpts**.
- Enforces **deterministic medication and electrolyte safety guardrails** (`K+ >= 5.2 mEq/L` hyperkalemia blocking RAAS suggestions, active NSAID toxicity alerts, acute creatinine spike detection for AKI, drug allergies / `NKDA`, and BP/HbA1c vitals).
- Mandates **Zero Auto-Dispatch Human-in-the-Loop (HIL) governance**: every recommended care action begins `PENDING_REVIEW` and requires explicit **Approve**, **Override**, or **Reject** sign-off from an authenticated **Nurse** or **Doctor**, stamped permanently into a unified clinical audit log.
- Exports **100% offline client-side clinical PDF dossiers** (`jsPDF` + `jspdf-autotable`) containing demographics, allergies, safety vitals, risk scores, shift handover notes, and review history.

> **Flagship Reference Patient (`NP-PT-00077` — Meenakshi Sundaram, 53F):** Demonstrates silent progression caught while eGFR stayed at or above `60 mL/min/1.73m²` (`89.4` on 1 Jan 2023 through `67.4` on 26 Dec 2024, full-series annualized slope `-17.75 mL/min/1.73m²/yr`), with allergy `Sulfa Drugs` and HIL-gated care actions queued for clinician review.

---

## 2. High-Level System Architecture

```mermaid
flowchart TB
    subgraph Client["1. Client Layer — Vercel (src/frontend/)"]
        UI["React 18 + TypeScript + Vite SPA<br/>HashRouter · Tailwind CSS · Recharts"]
        AuthUI["Auth Portal (#/login)<br/>JWT Bearer Session · OTP Flows"]
        PDF["Offline PDF Engine<br/>jsPDF + jspdf-autotable"]
        APIClient["Typed API Clients<br/>client.ts & auth.ts<br/>VITE_API_BASE_URL normalization"]
        UI --> APIClient
        AuthUI --> APIClient
        UI --> PDF
    end

    subgraph API["2. API & Governance Layer — Render (src/backend/)"]
        FastAPI["FastAPI + Uvicorn<br/>CORSMiddleware (https://*.vercel.app + localhost)"]
        RoutesAuth["routes_auth.py<br/>Register · OTP · Login · Reset · Notes"]
        RoutesWork["routes_worklist.py<br/>Metrics · Worklist · Patients · Lab Ingest"]
        RoutesAct["routes_actions.py<br/>Care Review Queue · Decision Gate"]
        RoutesAud["routes_audit.py<br/>Audit Trail · Unified Activity Logs"]
        AuthUtil["auth_utils.py<br/>PBKDF2-SHA256 · HS256 JWT · SMTP/Demo OTP"]
        FastAPI --> RoutesAuth
        FastAPI --> RoutesWork
        FastAPI --> RoutesAct
        FastAPI --> RoutesAud
        RoutesAuth --> AuthUtil
        RoutesAct --> AuthUtil
    end

    subgraph Intel["3. Clinical Intelligence & Rules Engine (src/agents/ & src/models/)"]
        Trend["Lab-Trend Agent<br/>CKD-EPI 2021 · Theil-Sen Slope · AKI Spike"]
        Feat["Feature Selection Agent<br/>36 Leak-Free Longitudinal Features"]
        XGB["Calibrated XGBoost vs. 4-Var KFRE<br/>models/artifacts/*.joblib"]
        SHAP["TreeSHAP Explainability<br/>Local Risk & Protective Drivers"]
        Guard["Clinical Guardrail Agent<br/>KDIGO TF-IDF Retriever · Drug-Lab Checks"]
        Trend --> Feat --> XGB --> SHAP --> Guard
    end

    subgraph Data["4. Persistence & Data Layer (SQLite + Tracked Artifacts)"]
        DB[("SQLite Runtime DB<br/>data/processed/nephropulse_hil.db<br/>(PostgreSQL-ready via DATABASE_URL)")]
        Parquet["Tracked Cohort Parquet Files (~162 KB)<br/>data/raw/patients.parquet<br/>longitudinal_labs.parquet<br/>claims_medications.parquet"]
        Artifacts["Model & Evaluation Artifacts<br/>xgboost_ckd_model.joblib<br/>calibrated_ckd_model.joblib<br/>benchmark_report.json · fairness_report.json"]
        AutoSeed["Auto-Bootstrap Startup Hook<br/>main.py lifespan() → services.py"]
        AutoSeed --> Parquet
        AutoSeed --> Artifacts
        AutoSeed --> DB
    end

    APIClient -- "HTTPS JSON + Bearer JWT" --> FastAPI
    RoutesWork --> Intel
    RoutesWork --> DB
    RoutesAct --> DB
    RoutesAud --> DB
    RoutesAuth --> DB
```

### 2.1 Technology Stack Matrix

| Layer | Technology | Version / Spec | Architectural Role |
|---|---|---|---|
| **Frontend Framework** | React + React DOM | `^18.3.1` | Component-based clinical UI |
| **Language & Build** | TypeScript + Vite | `^5.6.3` / `^5.4.11` | Strict typing, HMR dev server, production bundle |
| **Routing & State** | `react-router-dom` + `@tanstack/react-query` | `^7.10.1` / `^5.90.12` | `HashRouter` deep links + API caching & invalidation |
| **Styling & Icons** | Tailwind CSS + `lucide-react` | `^3.4.15` / `^0.460.0` | Utility-first styling, flat & curved tokens, crisp icons |
| **Data Visualization** | Recharts | `^2.13.3` | eGFR/UACR trajectory, TreeSHAP bars, risk distribution |
| **Offline PDF Export** | `jspdf` + `jspdf-autotable` | `^4.2.1` / `^5.0.9` | 100% client-side medical dossier & log PDF generation |
| **Fonts** | `@fontsource-variable/inter`, `@fontsource-variable/jetbrains-mono` + Google Fonts (`Merriweather`, `Prompt`, `JetBrains Mono`) | `^5.2.8` | Bundled + tabular numerals for IDs and labs |
| **Backend API** | FastAPI + Uvicorn | `>=0.115.0` / `>=0.30.0` | Async REST API, Pydantic validation, lifespan hooks |
| **ORM & Database** | SQLAlchemy 2.0 + SQLite (`DATABASE_URL` PostgreSQL-ready) | `>=2.0.0` | Relational persistence & non-destructive migrations |
| **Validation & HTTP** | Pydantic + HTTPX | `>=2.6.0` / `>=0.27.0` | Request/response schemas & integration testing |
| **ML & Calibration** | XGBoost + scikit-learn + SciPy | `>=2.1.0` / `>=1.4.0` / `>=1.12.0` | Risk classification, sigmoid calibration, TF-IDF RAG |
| **Explainability & Tracking** | SHAP + MLflow + Joblib | `>=0.46.0` / `>=2.16.0` / `>=1.4.0` | Local TreeSHAP attributions, run tracking, model artifacts |
| **Agent Orchestration** | LangGraph | `>=1.0.0` | Agentic triage pipeline composition |
| **Data Processing** | NumPy + Pandas + PyArrow | `>=1.26.0` / `>=2.2.0` / `>=15.0.0` | Cohort loading, Parquet I/O, feature engineering |
| **Testing & Docs** | pytest + `reportlab` + `python-pptx` | `>=8.0.0` / `>=4.0.0` / `>=1.0.0` | 54 automated unit & integration tests, slide/PDF generation |

---

## 3. End-to-End Clinical & Data Pipeline

### 3.1 Workflow 1: Real-Time Lab Ingestion & Risk Scoring

```mermaid
sequenceDiagram
    actor C as Clinician (Nurse / Doctor)
    participant FE as Vercel Frontend (React)
    participant API as FastAPI (routes_worklist.py)
    participant ENG as Agents & ML Engine
    participant DB as SQLite DB

    C->>FE: Add New Patient or New Lab Result
    FE->>API: POST /api/v1/patients or /api/v1/ingest/lab (+ Bearer JWT)
    API->>API: Validate schema & extract entered_by claims
    API->>ENG: run_agentic_triage(patient_row, lab_history, medications)
    ENG->>ENG: Compute CKD-EPI 2021 eGFR & Theil-Sen annualized slope
    ENG->>ENG: Build 36 longitudinal features → Calibrated XGBoost risk
    ENG->>ENG: Compute 4-Var KFRE baseline + local TreeSHAP drivers
    ENG->>ENG: Check drug-lab guardrails (NSAID, K+ >= 5.2, AKI spike) + KDIGO citations
    ENG-->>API: PatientTriageBundle + proposed PENDING_REVIEW actions
    API->>DB: Upsert PatientRecord (with entered_by_*) + ClinicalActionRecord(s)
    DB-->>API: Persisted record
    API-->>FE: WorklistItem JSON (updated risk %, slope, tier, pending count)
    FE->>FE: Invalidate React Query caches & show toast notification
```

### 3.2 Workflow 2: Multi-Clinician Care Review & Governance

```mermaid
sequenceDiagram
    actor N as Nurse (RN-104 · Priya Sharma)
    actor D as Doctor (DR-208 · Dr. Arjun Mehta)
    participant FE as Vercel Frontend
    participant API as FastAPI (routes_auth / routes_actions / routes_audit)
    participant DB as SQLite DB

    N->>FE: Open NP-PT-00077 dossier & inspect trajectory + SHAP
    N->>FE: Post Shift Handover Note
    FE->>API: POST /api/v1/patients/NP-PT-00077/notes (+ Nurse JWT)
    API->>DB: Insert PatientNoteRecord (entered_by: RN-104 · Nurse)
    N->>FE: Approve / Override / Reject care action
    FE->>API: POST /api/v1/actions/{action_id}/decision (+ Nurse JWT)
    API->>DB: Update ClinicalActionRecord + append AuditLogEntry

    D->>FE: Sign in as DR-208 & open Care Review & Logs
    FE->>API: GET /api/v1/actions/queue & GET /api/v1/audit/activity
    API->>DB: Fetch shared queue, notes & unified audit log
    DB-->>API: Nurse review + handover note visible immediately
    D->>FE: Sign off remaining action (Doctor Signed Off)
    FE->>API: POST /api/v1/actions/{action_id}/decision (+ Doctor JWT)
    API->>DB: Stamp actor_nurse_id = "DR-208 · Dr. Arjun Mehta (Doctor)"
    D->>FE: Click Download Report (PDF)
    FE->>FE: jsPDF renders 100% offline A4 clinical dossier in browser
```

---

## 4. Backend & API Architecture (`src/backend/`)

### 4.1 Module Responsibilities

| File Path | Responsibility |
|---|---|
| `src/backend/main.py` | FastAPI app entrypoint, lifespan auto-seeding & startup counts, CORS (`https://*.vercel.app` + local dev), mounts routers & optional `src/frontend/dist` static assets, `/health`. |
| `src/backend/database.py` | SQLAlchemy 2.0 engine (`REPO_ROOT`-resolved SQLite default or `DATABASE_URL` PostgreSQL), ORM models for all 7 tables, non-destructive `ALTER TABLE` column upgrades in `init_db()`. |
| `src/backend/auth_utils.py` | Stdlib PBKDF2-SHA256 password hashing (120,000 iterations), HS256 JWT creation/verification (12h TTL), password complexity policy, OTP generation/HMAC hashing, SMTP dispatch with Local Demo Mode fallback, idempotent seeding of `RN-104` and `DR-208`. |
| `src/backend/patient_meta.py` | Deterministic full names (e.g., `NP-PT-00077` → `Meenakshi Sundaram`), seeded drug allergies (`Sulfa Drugs`, `Penicillin`, default `NKDA`), follow-up interval calculation (`14/30/60/90` days), role sign-off label resolver (`Doctor Signed Off` / `Nurse Reviewed`). |
| `src/backend/schemas.py` | Pydantic request/response contracts for metrics, worklist, patient detail, lab ingest, patient creation, and nurse decisions. |
| `src/backend/services.py` | `REPO_ROOT`-resolved cohort loading, automatic synthetic dataset bootstrap fallback (`generate_and_save_dataset`), `upsert_triage_bundle()`, KPI aggregation, HIL state machine, and audit append logic. |
| `src/backend/api/routes_auth.py` | Clinician registration, OTP verification/resend, login, `/auth/me`, forgot/reset password, and shared patient handover notes (`GET/POST`). |
| `src/backend/api/routes_worklist.py` | Summary metrics, ranked worklist, patient detail dossier, live patient creation/scoring, and simulated Kafka/HL7 lab ingestion. |
| `src/backend/api/routes_actions.py` | Centralized Care Review queue (sorted `PENDING_REVIEW` first, then urgency, then steepest slope) and HIL-gated decision endpoint. |
| `src/backend/api/routes_audit.py` | Immutable decision audit trail, unified activity log combining decisions + notes + patient creations + seeded walkthrough entries, `/api/audit-logs` alias. |

### 4.2 Complete REST API Contract

| Domain | Method | Route | Auth | Purpose |
|---|---|---|---|---|
| **System** | `GET` | `/health` | Public | Liveness check (`{"status": "ok", "service": "nephropulse-hil-api", "version": "0.3.0"}`) |
| **System** | `GET` | `/` | Public | Serves `src/frontend/dist/index.html` when built, else redirects to `/docs` |
| **Auth & OTP** | `POST` | `/api/v1/auth/register` | Public | Register Nurse/Doctor, validate password policy & 10-digit mobile, issue 6-digit signup OTP |
| **Auth & OTP** | `POST` | `/api/v1/auth/verify-otp` | Public | Verify 6-digit signup OTP (10-min expiry), activate account, return Bearer JWT |
| **Auth & OTP** | `POST` | `/api/v1/auth/resend-otp` | Public | Re-issue 6-digit OTP for `signup` or `reset` purpose |
| **Auth & OTP** | `POST` | `/api/v1/auth/login` | Public | Sign in by Clinician ID or Email + password, return Bearer JWT & profile |
| **Auth & OTP** | `GET` | `/api/v1/auth/me` | **Required** | Return authenticated clinician profile from Bearer JWT (`401` if missing/invalid) |
| **Auth & OTP** | `POST` | `/api/v1/auth/forgot-password` | Public | Verify Clinician ID + registered 10-digit mobile, issue password reset OTP |
| **Auth & OTP** | `POST` | `/api/v1/auth/reset-password` | Public | Verify reset OTP and update PBKDF2 password hash |
| **Cohort & Overview** | `GET` | `/api/v1/metrics/summary` | Public | Live cohort KPIs, action status counts, and XGBoost vs. KFRE benchmark report |
| **Patients & Labs** | `GET` | `/api/v1/worklist` | Public | Prioritized triage queue ordered by `xgb_risk_prob` desc (`risk_tier`, `rapid_only`, `limit`) |
| **Patients & Labs** | `GET` | `/api/v1/patients/{patient_id}` | Public | Full dossier: trend report, KFRE, TreeSHAP, KDIGO citations, labs, meds, allergies, follow-up, actions |
| **Patients & Labs** | `POST` | `/api/v1/patients` | Optional JWT | Create and live-score new patient with `entered_by_*` clinician attribution |
| **Patients & Labs** | `POST` | `/api/v1/ingest/lab` | Public | Simulate Kafka/HL7 lab arrival, re-score patient & queue/update pending actions |
| **Care Review** | `GET` | `/api/v1/actions/queue` | Public | Centralized queue across all patients with exact `pending`, `approved`, `overridden_rejected`, `all` counts |
| **Care Review** | `POST` | `/api/v1/actions/{action_id}/decision` | Optional JWT | Approve / Override / Reject care action; stamps JWT clinician identity when provided |
| **Handover Notes** | `GET` | `/api/v1/patients/{patient_id}/notes` | Public | List shared Nurse/Doctor shift handover notes newest-first |
| **Handover Notes** | `POST` | `/api/v1/patients/{patient_id}/notes` | Optional JWT | Post shift handover note with author ID, name, role & timestamp |
| **Audit Logs** | `GET` | `/api/v1/audit` | Public | Immutable decision-only audit trail (`patient_id`, `limit`) |
| **Audit Logs** | `GET` | `/api/v1/audit/activity` | Public | Unified activity feed (decisions + handover notes + patient creation + seeded entries) |
| **Audit Logs** | `GET` | `/api/audit-logs` | Public | Alias for `/api/v1/audit/activity` |

### 4.3 Startup Lifecycle & Render Self-Sufficient Bootstrap
During `FastAPI(lifespan=lifespan)` startup in `src/backend/main.py`:
1. `init_db()` creates missing tables and applies non-destructive `ALTER TABLE` upgrades on `patients`.
2. `seed_worklist_from_parquet(db, limit=50)` resolves `REPO_ROOT / "data" / "raw"`.
   - The three required Parquet files (`patients.parquet`, `longitudinal_labs.parquet`, `claims_medications.parquet`, `~162 KB` total) are explicitly un-ignored in `.gitignore` and tracked in Git.
   - If ever missing on disk, `_ensure_raw_cohort_files()` automatically calls `generate_and_save_dataset(n_patients=200)` before seeding 50 patients (`23` rapid progressors including `NP-PT-00077`, `116` pending care actions).
3. `seed_demo_clinicians(db)` idempotently creates `RN-104` (*Priya Sharma*, Nurse) and `DR-208` (*Dr. Arjun Mehta*, Doctor).
4. `seed_initial_activity_logs(db)` seeds 5 initial walkthrough entries into `clinical_activity_logs` if empty.
5. Clear console logs emit exact patient and pending care action counts on every boot.

---

## 5. Data Model & Database Schema

All 7 ORM tables live in `src/backend/database.py` (default SQLite: `data/processed/nephropulse_hil.db`, PostgreSQL-ready via `DATABASE_URL`). Note that longitudinal lab observations and medication lists are stored as structured JSON columns on `patients` (`labs_history_json`, `medications_json`) alongside serialized triage bundles (`triage_bundle_json`).

```mermaid
erDiagram
    patients ||--o{ clinical_actions : "queues"
    patients ||--o{ patient_notes : "documents"
    clinical_actions ||--o{ audit_logs : "records"
    clinicians ||--o{ otp_codes : "verifies"

    patients {
        string patient_id PK
        string patient_name
        int age
        string sex
        bool is_female
        float bmi
        bool has_diabetes
        bool has_hypertension
        bool prior_aki
        float latest_egfr
        float egfr_slope
        float latest_uacr
        string kdigo_g_stage
        string kdigo_a_stage
        float xgb_risk_prob
        float kfre_5yr_prob
        string risk_tier
        bool is_rapid_progressor
        text allergies_json
        text triage_bundle_json
        text labs_history_json
        text medications_json
        string entered_by_id
        string entered_by_name
        string entered_by_role
        datetime entered_at
        datetime updated_at
    }

    clinical_actions {
        string action_id PK
        string patient_id FK
        string priority
        string action_title
        text rationale
        string kdigo_citation
        string status
        bool hil_approval_required
        string nurse_id
        string override_reason
        text nurse_notes
        datetime created_at
        datetime reviewed_at
    }

    audit_logs {
        int id PK
        string action_id FK
        string patient_id
        string previous_status
        string new_status
        string actor_nurse_id
        string override_reason
        text notes
        datetime timestamp
    }

    clinicians {
        int id PK
        string clinician_id UK
        string full_name
        string email UK
        string mobile_number
        string role
        string password_hash
        bool is_verified
        datetime created_at
    }

    otp_codes {
        int id PK
        string clinician_id
        string email
        string purpose
        string code_hash
        datetime expires_at
        bool used
        datetime created_at
    }

    patient_notes {
        int id PK
        string patient_id FK
        text note_text
        string entered_by_id
        string entered_by_name
        string entered_by_role
        datetime created_at
    }

    clinical_activity_logs {
        int id PK
        string event_type
        string patient_id
        string patient_name
        string actor_id
        string actor_name
        string actor_role
        text summary
        string reason
        text clinical_notes
        datetime timestamp
    }
```

### 5.1 Clinical Attribution & Provenance Fields
- **Patient Creation:** `patients.entered_by_id`, `entered_by_name`, `entered_by_role`, `entered_at`.
- **Action Sign-Off:** `clinical_actions.nurse_id` (stores full stamp `ClinicianID · Name (Role)` when JWT is attached), `override_reason`, `nurse_notes`, `reviewed_at`.
- **Immutable Audit Trail:** `audit_logs.actor_nurse_id` (widened to `String(128)`), `previous_status`, `new_status`, `override_reason`, `notes`, `timestamp`.
- **Shift Handover Notes:** `patient_notes.entered_by_id`, `entered_by_name`, `entered_by_role`, `created_at`.
- **Activity Feed:** `clinical_activity_logs.actor_id`, `actor_name`, `actor_role`, `event_type`, `summary`, `reason`, `clinical_notes`, `timestamp`.

---

## 6. Clinical Intelligence, ML & Safety Architecture

### 6.1 Mathematical & Clinical Foundations
- **Race-Free CKD-EPI 2021 eGFR:** Computed from serum creatinine, age, and biological sex without race adjustment (`src/agents/lab_trend_agent.py`).
- **Theil-Sen Annualized eGFR Slope:** Robust median pairwise slope across longitudinal visits so transient dehydration or a single outlier reading does not trigger false alarms.
- **Rapid Progression Trigger:** Annualized eGFR decline steeper than **`-5.0 mL/min/1.73m²/year`**.
- **Silent Stage 1–2 Detection:** Rapid progression flagged while `latest_egfr >= 60 mL/min/1.73m²` (where standard hospital rules stay silent).
- **Acute Creatinine Spike (AKI) Distinction:** Separate acute-injury flag when serum creatinine rises `+0.30 mg/dL` or `>= 1.5x` prior reading.

### 6.2 Model vs. 4-Variable KFRE Holdout Benchmark
*Source: `models/artifacts/benchmark_report.json` (`cohort_size = 1000`, `train_size = 800`, `test_size = 200`, `positive_prevalence = 0.143`, `calibration_method = sigmoid`, `screening_threshold = 0.2`, `feature_count = 36`).*

| Metric | Calibrated XGBoost (Holdout) | 4-Var KFRE Baseline (Holdout) | Lift Over KFRE |
|---|---:|---:|---:|
| **ROC AUC** | **0.9659** | 0.7193 | **+0.2466** |
| **PR AUC** | **0.8334** | 0.2445 | **+0.5889** |
| **Brier Score** *(lower is better)* | **0.0565** | 0.1784 | −0.1219 |
| **Recall** | **0.7931** | 0.2069 | +0.5862 |
| **Precision** | **0.7419** | 0.1935 | +0.5484 |
| **F1 Score** | **0.7667** | 0.2000 | +0.5667 |
| **Early-Stage Recall (G1/G2)** | **0.7727** | 0.0000 | **+0.7727** |

- **5-Fold Cross-Validation (XGBoost):** ROC-AUC `0.9486 ± 0.0386` · PR-AUC `0.8619 ± 0.0776`.
- **Top 10 Global TreeSHAP Drivers (`mean_abs_shap`):** `uacr_ratio_latest_to_first` (`0.9451`), `egfr_slope_annualized` (`0.9036`), `egfr_volatility_std` (`0.7600`), `observation_days` (`0.6641`), `egfr_total_change` (`0.5160`), `egfr_latest` (`0.3942`), `active_nsaid` (`0.3704`), `uacr_slope_annualized` (`0.3094`), `scr_delta` (`0.2890`), `bun_latest` (`0.2519`).
- **Subgroup Fairness Snapshot (`models/artifacts/fairness_report.json`):** Threshold `0.2` · Sex TPR gap `0.2108` (`Female 0.9167` vs. `Male 0.7059`, `n=90/110`) · Age TPR gap `0.2857` (`<50: 0.7143`, `50–65: 0.7143`, `>65: 1.0000`) · `fairness_pass: false` *(transparently surfaced for governance review rather than hidden).*

### 6.3 Explainability & Clinical Safety Guardrails
- **Local TreeSHAP Attribution:** Per-patient positive (risk-increasing) and negative (protective) drivers rendered visually in the workbench and exported into PDF reports.
- **KDIGO 2024 Guideline Retrieval:** Offline-safe TF-IDF cosine similarity over curated `KDIGO_GUIDELINE_CHUNKS` (`§1.3` rapid progression, `§3.2` BP/HbA1c targets, `§3.4` NSAID avoidance, `§3.5` RAAS blockade, and SGLT2i guidance).
- **Drug-Lab Safety Guardrails:**
  - **Hyperkalemia:** `K+ >= 5.2 mEq/L` blocks/holds ACEi/ARB initiation recommendations (highlighted `> 5.0 mEq/L` in header vitals).
  - **Blood Pressure:** `BP >= 140/90 mmHg` highlighted as elevated safety vital.
  - **Nephrotoxic Exposure:** Active NSAIDs (e.g., Ibuprofen) flagged for reconciliation; protective SGLT2i/RAAS tracked separately.
  - **Allergies:** Displayed inline on every patient header (`NKDA` when empty; e.g., `Sulfa Drugs` for `NP-PT-00077`).
- **Zero Auto-Dispatch Governance Principle:** No AI-generated order is ever dispatched automatically. Every proposed action starts strictly `PENDING_REVIEW` (`hil_approval_required = true`). Overriding or rejecting requires a written justification stored permanently in `audit_logs`.

---

## 7. Frontend & Clinical UX Architecture (`src/frontend/`)

### 7.1 Route Map (`HashRouter`)

| Route | Component | Purpose |
|---|---|---|
| `#/login` | `AuthPortal.tsx` | Clinician Sign In, single-viewport Create Account, Email OTP Verification, Forgot/Reset Password, subtle Demo Credentials toggle |
| `#/` and `#/overview` | `Overview.tsx` | Minimal formula strip, 5 uniform KPI boxes with direct filter links, `eGFR vs. 60` chart, Tier/Stage distribution, Top 5 Risk table, Pending Actions preview |
| `#/workbench` & `#/workbench/:patientId` | `Workbench.tsx` | Ranked risk worklist (`rapid`, `tier` query param support), pinned patients strip, `PatientCanvas` workspace with sticky sub-tabs |
| `#/patient/:patientId` | `PatientRecordPage.tsx` | Full-page printable patient record with demographics, allergies, safety vitals, handover notes, actions & lab history |
| `#/approvals` & `#/care-review` | `Approvals.tsx` | 4-tab Care Review & Logs console (`Pending Review`, `Approved`, `Overridden / Rejected`, `Activity Logs` + PDF export) |
| `#/benchmark` | `Benchmark.tsx` | Risk Accuracy view comparing Calibrated XGBoost vs. 4-variable KFRE holdout metrics & global drivers |
| `#/guide` | `Guide.tsx` | Plain-language clinical workflow, thresholds, and acknowledgements |

### 7.2 Key Frontend Architectural Patterns
- **API Client Abstraction:** `buildApiUrl()` in `src/frontend/src/api/client.ts` normalizes `import.meta.env.VITE_API_BASE_URL ?? ''` with zero double slashes and automatically attaches `Authorization: Bearer <token>` across both `client.ts` and `auth.ts`.
- **Navigation Shell & Wayfinding:** `AppShell.tsx` pairs a reflowing curved left nav rail (`72px → 232px` flex push, zero overlap) with a static single-row horizontal split top header (brand card + status/actions/session card), sticky patient sub-tabs, and a global `Ctrl+K` command palette (`CommandPaletteModal.tsx`) searching by Patient Full Name or ID.
- **100% Offline Client-Side PDF Engine:** `src/frontend/src/lib/pdfReport.ts` uses `jsPDF` + `jspdf-autotable` to generate formal A4 clinical dossiers and activity log PDFs entirely in the browser with zero external API calls.
- **Accessibility & Motion Compliance:** Single `<h1>` per route, `aria-live="polite"` + role-aware (`alert`/`status`) toast notifications, focus-trapped `Modal` with `Escape` close, `JetBrains Mono` `tabular-nums`, and full `@media (prefers-reduced-motion: reduce)` support.
- **Interactive Clinical Guidance:** Plain-language clinical help page (`Guide.tsx`) and structured intent-scoped review guidance keep clinician interactions strictly grounded to CKD workflows.

---

## 8. Security, Authentication & Compliance Architecture

- **Role-Based Access & Identity:** Supports `Nurse` and `Doctor` roles with unique `clinician_id` (e.g., `RN-104`, `DR-208`), unique `email`, and 10-digit `mobile_number`.
- **Password Policy & Hashing:** Both client (`AuthPortal.tsx`) and server (`validate_password_policy`) enforce `>= 8` chars, `1` uppercase, `1` digit, and `1` special symbol. Passwords are stored using **PBKDF2-SHA256** (`120,000` iterations, random 16-byte per-user salt) verified via `hmac.compare_digest`.
- **JWT Session Tokens:** HS256-signed Bearer tokens (`12h` TTL) generated using `JWT_SECRET` (configurable via environment variable).
- **OTP Verification & Password Reset:** 6-digit CSPRNG codes (`secrets.randbelow`) stored HMAC-SHA256 hashed in `otp_codes` with 10-minute expiration, single-use flag, and invalidation of prior unused codes. Dispatches via SMTP when `SMTP_EMAIL`/`SMTP_APP_PASSWORD` are configured; falls back cleanly to Local Demo Mode (`demo_otp_preview` + terminal log) when unset.
- **CORS & Secret Hygiene:** `CORSMiddleware` allows `https://*.vercel.app` via `allow_origin_regex` alongside localhost dev origins (`5173`, `8000`) with `allow_credentials=True`. `.env` is excluded via `.gitignore`; `.env.example` documents required keys.
- **Clinical Compliance Disclaimer:** NephroPulse is a **clinical decision-support prototype** trained and demonstrated on a **synthetic CKD cohort** (seeded deterministically with Kaggle-inspired distributions). It is non-diagnostic and requires licensed clinician review for any care decision.

---

## 9. Deployment, Infrastructure & Operations

| Component | Host | Configuration | Environment Variables |
|---|---|---|---|
| **Source Control** | GitHub (`main`) | https://github.com/Sanjayvignesh2903/nephropulse | Tracked runtime Parquet cohort (`~162 KB`) + trained `.joblib` artifacts |
| **Frontend SPA** | Vercel | Root: `src/frontend` · Build: `npm run build` · Output: `dist` | `VITE_API_BASE_URL=https://nephropulse-api.onrender.com` |
| **Backend API** | Render | Start: `uvicorn src.backend.main:app --host 0.0.0.0 --port $PORT` | `JWT_SECRET`, optional `DATABASE_URL`, optional `SMTP_HOST/PORT/EMAIL/APP_PASSWORD` |

### 9.1 Operational Characteristics & Mitigations
- **Cold Starts (Render Free Tier):** First request after inactivity may take 20–50 seconds while the container spins up and runs lifespan seeding (`50` patients + `116` pending actions + demo users + 5 initial logs).
- **Ephemeral SQLite Filesystem:** Redeploying on Render resets local SQLite to the clean seeded 50-patient baseline unless `DATABASE_URL` points to managed PostgreSQL.
- **Resilient Startup:** All file paths use `REPO_ROOT = Path(__file__).resolve().parents[2]`, and `_ensure_raw_cohort_files()` auto-generates cohort data if Parquet files are ever absent.

---

## 10. Known Limitations & Enterprise Scalability Roadmap

| Area | Current Prototype (Week-4 Evaluation) | Enterprise Hospital Production Target |
|---|---|---|
| **Database** | Local/ephemeral SQLite (`nephropulse_hil.db`) | Managed PostgreSQL with encryption at rest, automated backups & PgBouncer |
| **Lab Data Feed** | Simulated ingestion endpoint (`POST /api/v1/ingest/lab`) + `kafka_producer.py` | Live Apache Kafka / HL7 FHIR R4 Observation streaming & Apache Iceberg lakehouse |
| **Authentication** | PBKDF2 + HS256 JWT + SMTP/Demo OTP fallback | Enterprise SSO (OAuth2/OIDC/SAML), MFA, enforced auth on all clinical endpoints, rotating KMS secrets |
| **API Security** | Open demo read endpoints, optional JWT on `/decision`, public `/docs` | Strict RBAC middleware on all `/api/v1/*` routes, security headers, rate limiting, disabled public `/docs` |
| **Email Delivery** | SMTP (`smtp.gmail.com:587`) / Local Demo OTP | Transactional HTTPS API (e.g., Brevo / SendGrid) with bounce/audit tracking |
| **Audit Storage** | SQLite `audit_logs` + client-side PDF export | Immutable WORM object storage (HIPAA / SOC 2 compliant retention) |
| **Model Fairness** | Transparent subgroup TPR gap surfaced (`fairness_pass: false`) | Re-calibration / subgroup threshold optimization on real multi-center EHR cohorts |
| **Frontend Bundle** | Single Vite JS chunk (`~1.26 MB`, gzip `~373 kB`) | Route-level `React.lazy()` code splitting & manual chunks for `recharts`/`jspdf` |

---

*Generated directly from verified repository source files on December 24, 2026.*
