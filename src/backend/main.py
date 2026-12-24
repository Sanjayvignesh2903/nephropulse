"""FastAPI Entrypoint for NephroPulse Human-in-the-Loop (HIL) Workbench."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from src.backend.api.routes_actions import router as actions_router
from src.backend.api.routes_audit import alias_router as audit_alias_router
from src.backend.api.routes_audit import router as audit_router
from src.backend.api.routes_audit import seed_initial_activity_logs
from src.backend.api.routes_auth import router as auth_router
from src.backend.api.routes_worklist import router as worklist_router
from src.backend.auth_utils import seed_demo_clinicians
from src.backend.database import SessionLocal, init_db
from src.backend.services import seed_worklist_from_parquet


REPO_ROOT = Path(__file__).resolve().parents[2]
FRONTEND_DIST = REPO_ROOT / "src" / "frontend" / "dist"


@asynccontextmanager
async def lifespan(app: FastAPI):
    from src.backend.database import ClinicalActionRecord, PatientRecord

    init_db()
    db = SessionLocal()
    try:
        seeded = seed_worklist_from_parquet(db, limit=50)
        total_patients = db.query(PatientRecord).count()
        pending_actions = (
            db.query(ClinicalActionRecord)
            .filter(ClinicalActionRecord.status == "PENDING_REVIEW")
            .count()
        )
        if seeded > 0:
            print(
                f"[INFO] Seeded NephroPulse clinical worklist with {seeded} patients "
                f"({pending_actions} pending care actions)."
            )
        else:
            print(
                f"[INFO] NephroPulse worklist ready: {total_patients} patients, "
                f"{pending_actions} pending care actions."
            )
        seeded_users = seed_demo_clinicians(db)
        if seeded_users > 0:
            print(f"[INFO] Seeded {seeded_users} demo clinician accounts (RN-104, DR-208).")
        seeded_logs = seed_initial_activity_logs(db)
        if seeded_logs > 0:
            print(f"[INFO] Seeded {seeded_logs} initial clinical activity logs.")
    finally:
        db.close()
    yield


app = FastAPI(
    title="NephroPulse Clinical API",
    description="Early Kidney Care Monitoring, Patient Risk Review & Shared Clinical Audit Log",
    version="0.4.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
    ],
    allow_origin_regex=r"^https://.*\.vercel\.app$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(worklist_router)
app.include_router(actions_router)
app.include_router(audit_router)
app.include_router(audit_alias_router)

if (FRONTEND_DIST / "assets").exists():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIST / "assets")), name="frontend-assets")


@app.get("/", include_in_schema=False)
def serve_frontend_or_docs():
    index_file = FRONTEND_DIST / "index.html"
    if index_file.exists():
        return FileResponse(str(index_file))
    return RedirectResponse(url="/docs")


@app.get("/health", tags=["System"])
def health_check():
    return {"status": "ok", "service": "nephropulse-hil-api", "version": "0.3.0"}
