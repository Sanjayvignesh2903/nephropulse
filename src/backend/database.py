"""SQLAlchemy 2.0 Database Engine, ORM Models & HIL State Machine for NephroPulse.

Defaults to local SQLite (`data/processed/nephropulse_hil.db`) for zero-friction
local demos, and seamlessly supports PostgreSQL via `DATABASE_URL` environment variable.
"""

from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Generator
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text, create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker


REPO_ROOT = Path(__file__).resolve().parents[2]


def get_database_url() -> str:
    default_db = REPO_ROOT / "data" / "processed" / "nephropulse_hil.db"
    default_db.parent.mkdir(parents=True, exist_ok=True)
    return os.getenv("DATABASE_URL", f"sqlite:///{default_db.as_posix()}")


class Base(DeclarativeBase):
    pass


class PatientRecord(Base):
    """Persisted patient risk snapshot, medications & serialized triage bundle."""
    __tablename__ = "patients"

    patient_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    age: Mapped[int] = mapped_column(Integer, nullable=False)
    sex: Mapped[str] = mapped_column(String(4), nullable=False)
    is_female: Mapped[bool] = mapped_column(Boolean, nullable=False)
    bmi: Mapped[float] = mapped_column(Float, default=27.5)
    has_diabetes: Mapped[bool] = mapped_column(Boolean, default=False)
    has_hypertension: Mapped[bool] = mapped_column(Boolean, default=False)
    prior_aki: Mapped[bool] = mapped_column(Boolean, default=False)
    latest_egfr: Mapped[float] = mapped_column(Float, nullable=False)
    egfr_slope: Mapped[float] = mapped_column(Float, nullable=False)
    latest_uacr: Mapped[float] = mapped_column(Float, nullable=False)
    kdigo_g_stage: Mapped[str] = mapped_column(String(8), nullable=False)
    kdigo_a_stage: Mapped[str] = mapped_column(String(8), nullable=False)
    xgb_risk_prob: Mapped[float] = mapped_column(Float, nullable=False, index=True)
    kfre_5yr_prob: Mapped[float] = mapped_column(Float, nullable=False)
    risk_tier: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    is_rapid_progressor: Mapped[bool] = mapped_column(Boolean, default=False)
    triage_bundle_json: Mapped[str] = mapped_column(Text, nullable=False)
    labs_history_json: Mapped[str] = mapped_column(Text, nullable=False)
    medications_json: Mapped[str] = mapped_column(Text, default="[]")
    patient_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    allergies_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    entered_by_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    entered_by_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    entered_by_role: Mapped[str | None] = mapped_column(String(32), nullable=True)
    entered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class ClinicalActionRecord(Base):
    """Nurse HIL-gated action item (starts strictly PENDING_REVIEW)."""
    __tablename__ = "clinical_actions"

    action_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    patient_id: Mapped[str] = mapped_column(String(32), ForeignKey("patients.patient_id"), index=True)
    priority: Mapped[str] = mapped_column(String(16), nullable=False)
    action_title: Mapped[str] = mapped_column(String(256), nullable=False)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    kdigo_citation: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="PENDING_REVIEW", index=True)
    hil_approval_required: Mapped[bool] = mapped_column(Boolean, default=True)
    nurse_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    override_reason: Mapped[str | None] = mapped_column(String(128), nullable=True)
    nurse_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class AuditLogEntry(Base):
    """Immutable append-only audit trail for every HIL nurse decision."""
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    action_id: Mapped[str] = mapped_column(String(64), ForeignKey("clinical_actions.action_id"), index=True)
    patient_id: Mapped[str] = mapped_column(String(32), index=True)
    previous_status: Mapped[str] = mapped_column(String(24), nullable=False)
    new_status: Mapped[str] = mapped_column(String(24), nullable=False)
    actor_nurse_id: Mapped[str] = mapped_column(String(128), nullable=False)
    override_reason: Mapped[str | None] = mapped_column(String(128), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class ClinicianRecord(Base):
    """Registered Nurse / Doctor accounts for shared multi-clinician access."""
    __tablename__ = "clinicians"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    clinician_id: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(128), nullable=False)
    email: Mapped[str] = mapped_column(String(256), unique=True, nullable=False, index=True)
    mobile_number: Mapped[str] = mapped_column(String(32), nullable=False)
    role: Mapped[str] = mapped_column(String(16), nullable=False)  # Nurse | Doctor
    password_hash: Mapped[str] = mapped_column(String(256), nullable=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class OtpCodeRecord(Base):
    """One-time verification codes for clinician sign-up and password reset."""
    __tablename__ = "otp_codes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    clinician_id: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    email: Mapped[str] = mapped_column(String(256), nullable=False)
    purpose: Mapped[str] = mapped_column(String(16), nullable=False)  # signup | reset
    code_hash: Mapped[str] = mapped_column(String(256), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class PatientNoteRecord(Base):
    """Shared clinical notes entered by authenticated Nurses and Doctors."""
    __tablename__ = "patient_notes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    patient_id: Mapped[str] = mapped_column(String(32), ForeignKey("patients.patient_id"), index=True)
    note_text: Mapped[str] = mapped_column(Text, nullable=False)
    entered_by_id: Mapped[str] = mapped_column(String(32), nullable=False)
    entered_by_name: Mapped[str] = mapped_column(String(128), nullable=False)
    entered_by_role: Mapped[str] = mapped_column(String(16), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class ClinicalActivityLog(Base):
    """Additional clinical activity records (lab entries, seeded walkthrough logs, patient creation)."""
    __tablename__ = "clinical_activity_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    event_type: Mapped[str] = mapped_column(String(48), nullable=False, index=True)
    patient_id: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    patient_name: Mapped[str] = mapped_column(String(128), nullable=False)
    actor_id: Mapped[str] = mapped_column(String(64), nullable=False)
    actor_name: Mapped[str] = mapped_column(String(128), nullable=False)
    actor_role: Mapped[str] = mapped_column(String(32), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    reason: Mapped[str | None] = mapped_column(String(128), nullable=True)
    clinical_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


def build_engine(database_url: str | None = None):
    url = database_url or get_database_url()
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    return create_engine(url, connect_args=connect_args, future=True)


engine = build_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def init_db(target_engine=None) -> None:
    eng = target_engine or engine
    insp = inspect(eng)
    if insp.has_table("patients"):
        existing_cols = {col["name"] for col in insp.get_columns("patients")}
        if "medications_json" not in existing_cols or "bmi" not in existing_cols:
            Base.metadata.drop_all(bind=eng)
        else:
            add_cols = [
                ("patient_name", "VARCHAR(128)"),
                ("allergies_json", "TEXT"),
                ("entered_by_id", "VARCHAR(64)"),
                ("entered_by_name", "VARCHAR(128)"),
                ("entered_by_role", "VARCHAR(32)"),
                ("entered_at", "DATETIME"),
            ]
            with eng.begin() as conn:
                for col_name, col_type in add_cols:
                    if col_name not in existing_cols:
                        conn.execute(text(f"ALTER TABLE patients ADD COLUMN {col_name} {col_type}"))
    Base.metadata.create_all(bind=eng)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
