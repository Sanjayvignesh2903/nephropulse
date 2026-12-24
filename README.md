# NephroPulse (PredictMed)

**Early Kidney Care · Real-Time Clinical Monitoring & Multi-Clinician Governance Platform**  
**Virtusa Jatayu Season 6 — Use Case: PredictMed** · **Team `FUEGO X`**

- **Team Leader:** Rithik Roshan S
- **Team Members:** Sanjay Vignesh R, Aishwarya B

---

## Live Links & Deliverables

| Resource | Link |
|---|---|
| **Live Web App (Vercel)** | https://nephropulse.vercel.app/ |
| **Live Backend API (Render)** | https://nephropulse-api.onrender.com |
| **Interactive API Docs (Swagger)** | https://nephropulse-api.onrender.com/docs |
| **API Health Check** | https://nephropulse-api.onrender.com/health |
| **GitHub Repository** | https://github.com/Sanjayvignesh2903/nephropulse |
| **System Architecture Doc (Markdown)** | [docs/ARCHITECTURE_DOCUMENT.md](docs/ARCHITECTURE_DOCUMENT.md) |
| **System Architecture Doc (A4 Print-Ready HTML)** | [docs/NephroPulse_Architecture_Document.html](docs/NephroPulse_Architecture_Document.html) |
| **Evaluation Pitch Deck (12-Slide PPTX)** | [docs/NephroPulse_Presentation.pptx](docs/NephroPulse_Presentation.pptx) |

### Demo Clinician Credentials
| Role | Clinician ID | Email | Password |
|---|---|---|---|
| **Nurse** | `RN-104` | `priya.nurse@nephropulse.org` | `Nurse@1040` |
| **Doctor** | `DR-208` | `arjun.md@nephropulse.org` | `Doctor@2080` |

> *Note:* Demo accounts are idempotently seeded on every server startup. New accounts created via Sign Up use **6-digit Email OTP verification** (powered by **Brevo HTTPS API** on Render, SMTP fallback, or Local Demo Mode when unset).

---

## 1. Project Overview

Standard hospital Electronic Health Record (EHR) alerts and static calculators like the **4-variable Kidney Failure Risk Equation (KFRE)** wait until **eGFR drops below `60 mL/min/1.73m²`**, after roughly half of functional nephron reserve may already be lost.

**NephroPulse** catches **Stage 1–2 silent rapid progressors** early by tracking longitudinal lab trajectories, medications, safety vitals, and clinician sign-off workflows:

- **Longitudinal Early Detection:** Computes race-free **CKD-EPI 2021 eGFR** and robust **Theil-Sen annualized eGFR slopes**, flagging rapid decline **`> 5.0 mL/min/1.73m²/year`** even while eGFR remains **`>= 60`**.
- **Calibrated Risk & Explainability:** Combines 36 leak-free longitudinal features into a **sigmoid-calibrated XGBoost model** benchmarked against 4-variable KFRE, with per-patient **TreeSHAP** risk/protective drivers and **KDIGO 2024** guideline citations.
- **Deterministic Safety Guardrails:** Flags drug allergies (`NKDA` when none), active nephrotoxic **NSAIDs** vs. renal-protective **SGLT2i/RAAS**, **hyperkalemia** (`K+ >= 5.2 mEq/L` blocking RAAS suggestions), elevated **BP** (`>= 140/90`), **HbA1c**, and **acute creatinine spikes** (`+0.30 mg/dL` or `>= 1.5×` prior).
- **Zero Auto-Dispatch Governance:** Every recommended action begins `PENDING_REVIEW` and requires explicit **Approve**, **Override**, or **Reject** sign-off from a **Nurse** or **Doctor**, permanently stamped into the unified **Care Review & Audit Log** with local timezone conversion.
- **100% Offline Clinical PDF Export:** Client-side `jsPDF` + `jspdf-autotable` generates formal A4 patient dossiers and activity log PDFs directly in the browser.
- **Flagship Reference Patient (`NP-PT-00077` — Meenakshi Sundaram, 53F):** eGFR `89.39 → 50.09 mL/min/1.73m²` (`89.4` → `67.4` while still above 60), slope **`-17.75 mL/min/yr`**, **4-Var KFRE: `1.25%` (LOW)** vs. **NephroPulse: `87.0%` (CRITICAL)**, active `Ibuprofen` (NSAID) vs. `Empagliflozin` (SGLT2i), allergy `Sulfa Drugs`.

---

## 2. System Architecture

```mermaid
flowchart TB
    subgraph Client["1. Client Layer — Vercel (src/frontend/)"]
        UI["React 18 + TypeScript + Vite SPA<br/>HashRouter · Tailwind CSS · Recharts"]
        AuthUI["Auth Portal (#/login)<br/>30-day JWT Session · Remember Login ID · OTP"]
        PDF["Offline PDF Engine<br/>jsPDF + jspdf-autotable"]
        APIC["API Clients (client.ts & auth.ts)<br/>VITE_API_BASE_URL Normalization"]
        UI --> APIC
        AuthUI --> APIC
        UI --> PDF
    end

    subgraph API["2. API & Governance Layer — Render (src/backend/)"]
        FastAPI["FastAPI + Uvicorn<br/>CORSMiddleware (https://*.vercel.app + localhost)"]
        Routes["routes_auth · routes_worklist<br/>routes_actions · routes_audit"]
        AuthUtil["auth_utils.py<br/>PBKDF2-SHA256 · HS256 JWT · Brevo HTTPS / SMTP OTP"]
        FastAPI --> Routes --> AuthUtil
    end

    subgraph Intel["3. Clinical Intelligence & Safety Engine"]
        Trend["Lab-Trend Agent (CKD-EPI 2021 · Theil-Sen · AKI)"]
        ML["36 Features → Calibrated XGBoost vs 4-Var KFRE"]
        Guard["TreeSHAP · KDIGO TF-IDF · Safety Guardrails"]
        Trend --> ML --> Guard
    end

    subgraph Data["4. Persistence & Data Layer"]
        DB[("SQLite Runtime DB (7 tables)<br/>PostgreSQL-ready via DATABASE_URL")]
        Parquet["Tracked Cohort Parquet (~162 KB)<br/>+ Auto-Bootstrap Fallback"]
        Artifacts["Trained Model Artifacts<br/>*.joblib · benchmark_report.json · fairness_report.json"]
    end

    APIC -- "HTTPS JSON + Bearer JWT" --> FastAPI
    Routes --> Intel
    Routes --> DB
    Parquet --> DB
    Artifacts --> ML
```

For full sequence diagrams, ER schema, REST API contract, security details, and scalability roadmap, see **[docs/ARCHITECTURE_DOCUMENT.md](docs/ARCHITECTURE_DOCUMENT.md)**.

---

## 3. Holdout Benchmark: Calibrated XGBoost vs. 4-Var KFRE

*Source: `models/artifacts/benchmark_report.json` (`n = 1000` cohort, `800` train / `200` holdout, `36` leak-free features, sigmoid calibration, threshold `0.2`).*

| Metric | Calibrated XGBoost | 4-Var KFRE Baseline | Lift |
|---|---:|---:|---:|
| **ROC AUC** | **0.9659** | 0.7193 | **+0.2466** |
| **PR AUC** | **0.8334** | 0.2445 | **+0.5889** |
| **Brier Score** *(lower is better)* | **0.0565** | 0.1784 | **−0.1219** |
| **Recall** | **0.7931** | 0.2069 | **+0.5862** |
| **Precision** | **0.7419** | 0.1935 | **+0.5484** |
| **F1 Score** | **0.7667** | 0.2000 | **+0.5667** |
| **Early-Stage Recall (G1/G2)** | **0.7727** | 0.0000 | **+0.7727** |

- **5-Fold Cross-Validation (XGBoost):** ROC-AUC `0.9486 ± 0.0386` · PR-AUC `0.8619 ± 0.0776`.
- **Fairness Audit (`models/artifacts/fairness_report.json`):** Transparently tracks subgroup TPR gaps (`Sex: 0.2108`, `Age: 0.2857`, `fairness_pass: false`) for governance visibility prior to real-world EHR recalibration.

---

## 4. Key Features Implemented

- **Minimal Formula-Driven Overview:** Compact formula pills (`ΔeGFR < −5/yr`, `eGFR ≥ 60`, `K⁺ ≥ 5.2 · BP ≥ 140/90`) with hover explanations, 5 uniform KPI boxes with direct filter links, longitudinal `eGFR vs. 60` chart, Tier/Stage distributions, and Top 5 Risk table.
- **Responsive Mobile & Desktop Navigation:** Desktop reflowing curved navy nav rail (`72px → 232px`) + mobile slide-out drawer opened by tapping the top-left **NephroPulse** icon.
- **Patient Workbench & Full-Page Dossier:** Ranked risk list, pinned patients, `Ctrl+K` global search by name or ID, sticky sub-tabs, high-contrast **Early Rapid Decline** banner, allergies, safety vitals (`K+`, `BP`, `HbA1c`), Shift Handover Notes, and Care Actions.
- **Care Review & Unified Audit Logs:** 4-tab console (`Pending Review`, `Approved`, `Overridden / Rejected`, `Activity Logs` + PDF export) with role sign-off badges (`Nurse Reviewed` / `Doctor Signed Off`) and automatic UTC → local timezone formatting.
- **Authentication & Recovery:** Role-based Nurse/Doctor accounts, 8+ char strong password policy, PBKDF2-SHA256 hashing (`120,000` iterations), **Brevo HTTPS OTP email delivery**, Forgot/Reset Password (`ID + Mobile`), permanent Login ID recall, and resilient 30-day JWT sessions.
- **Self-Sufficient Render Deployment:** Runtime cohort Parquet files (`~162 KB`) are tracked in Git with automatic synthetic generation fallback and `REPO_ROOT`-relative paths so clean deployments boot immediately with **50 patients · 23 rapid progressors · 18 early G1–G2 · 116 pending care actions**.

---

## 5. Technology Stack

- **Frontend (`src/frontend/`):** React 18, TypeScript, Vite, Tailwind CSS, `react-router-dom` (`HashRouter`), `@tanstack/react-query`, Recharts, `lucide-react`, `jspdf`, `jspdf-autotable`
- **Backend (`src/backend/`):** FastAPI, Uvicorn, Pydantic v2, SQLAlchemy 2.0 (SQLite default / PostgreSQL via `DATABASE_URL`), `httpx` (Brevo HTTPS API)
- **ML & Clinical Engine (`src/agents/`, `src/models/`):** XGBoost, scikit-learn, SciPy, SHAP (TreeSHAP), MLflow, LangGraph, NumPy, Pandas, PyArrow, Joblib
- **Testing & Docs:** `pytest` (`54 passed`), `python-pptx`, `matplotlib`, `reportlab`

---

## 6. Repository Structure

```text
nephropulse/
├── config/                     # KDIGO guideline & model configs
├── data/
│   ├── raw/                    # Tracked runtime cohort Parquet files (~162 KB)
│   ├── processed/              # Local SQLite DB & engineered features
│   └── seeds/                  # Cleaned Kaggle CKD seed dataset
├── docs/
│   ├── ARCHITECTURE_DOCUMENT.md
│   ├── NephroPulse_Architecture_Document.html
│   ├── NephroPulse_Presentation.pptx
│   └── generate_ppt.py
├── models/artifacts/           # Trained XGBoost/calibrated models & JSON reports
├── src/
│   ├── agents/                 # Lab-trend, feature-selection & guardrail agents
│   ├── backend/                # FastAPI app, ORM models, auth/OTP & API routes
│   ├── frontend/               # React + TypeScript + Vite web application
│   ├── ingestion/              # Seed cleaner, synthetic generator & Kafka producer
│   └── models/                 # KFRE baseline, XGBoost, SHAP & MLflow registry
├── tests/                      # Unit & integration test suites (54 tests)
├── .env.example                # Environment variable template
└── requirements.txt
```

---

## 7. Run Locally

### Backend (FastAPI)
```bash
pip install -r requirements.txt
uvicorn src.backend.main:app --reload --host 127.0.0.1 --port 8000
```
API docs: `http://127.0.0.1:8000/docs` · Health: `http://127.0.0.1:8000/health`

### Frontend (Vite Dev Server)
```bash
cd src/frontend
npm install
npm run dev
```
Open `http://127.0.0.1:5173` (proxies `/api` and `/health` to `http://127.0.0.1:8000`).

### Run Automated Tests & Frontend Build
```bash
pytest tests -q
cd src/frontend && npm run build
```

---

## 8. Environment Variables (`.env.example`)

| Variable | Purpose |
|---|---|
| `JWT_SECRET` | Secret key for HS256 clinician session tokens (set strongly in production) |
| `DATABASE_URL` | Optional PostgreSQL connection string (defaults to local SQLite) |
| `BREVO_API_KEY` | Brevo Transactional HTTPS API key for real OTP emails (recommended on Render) |
| `BREVO_SENDER_EMAIL` | Verified sender email address in Brevo |
| `BREVO_SENDER_NAME` | Sender display name (default: `NephroPulse`) |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_EMAIL`, `SMTP_APP_PASSWORD` | Optional SMTP fallback |
| `VITE_API_BASE_URL` | Frontend env var pointing Vercel to `https://nephropulse-api.onrender.com` |

---

## 9. Compliance Disclaimer

NephroPulse is a **clinical decision-support prototype** evaluated on a **synthetic CKD cohort**. It is non-diagnostic and requires licensed clinician review for any patient care decision.
