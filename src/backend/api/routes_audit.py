"""Unified Clinical Audit & Activity Log Routes + Demo Log Seeding."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import desc
from sqlalchemy.orm import Session

from src.backend.database import (
    AuditLogEntry,
    ClinicalActivityLog,
    PatientNoteRecord,
    PatientRecord,
    get_db,
)
from src.backend.patient_meta import get_default_patient_name
from src.backend.schemas import AuditLogItem

router = APIRouter(prefix="/api/v1", tags=["Audit Log"])
alias_router = APIRouter(prefix="/api", tags=["Audit Log Aliases"])


class UnifiedActivityLogItem(BaseModel):
    id: str
    event_type: str
    patient_id: str
    patient_name: str
    actor_id: str
    actor_name: str
    actor_role: str
    summary: str
    reason: Optional[str] = None
    clinical_notes: Optional[str] = None
    timestamp: datetime


def _parse_actor_stamp(stamp: str) -> tuple[str, str, str]:
    raw = (stamp or "RN-104").strip()
    role = "Doctor" if ("doctor" in raw.lower() or raw.upper().startswith("DR-")) else "Nurse"
    if "·" in raw:
        parts = raw.split("·", 1)
        actor_id = parts[0].strip()
        name_part = parts[1].strip()
        if "(" in name_part and name_part.endswith(")"):
            name_part = name_part.rsplit("(", 1)[0].strip()
        return actor_id, name_part or actor_id, role
    return raw, raw, role


def seed_initial_activity_logs(db: Session) -> int:
    """Seeds 5 realistic walkthrough log entries once on startup if table is empty."""
    if db.query(ClinicalActivityLog).count() > 0:
        return 0
    now = datetime.now(timezone.utc)
    samples = [
        ClinicalActivityLog(
            event_type="Lab Entered",
            patient_id="NP-PT-00077",
            patient_name="Meenakshi Sundaram",
            actor_id="RN-104",
            actor_name="Priya Sharma",
            actor_role="Nurse",
            summary="Follow-up renal panel recorded (eGFR 67.4, Scr 1.00 mg/dL, K+ 4.4 mEq/L).",
            reason=None,
            clinical_notes="Patient advised hydration prior to repeat testing.",
            timestamp=now - timedelta(hours=6),
        ),
        ClinicalActivityLog(
            event_type="Nurse Review",
            patient_id="NP-PT-00040",
            patient_name="Rajesh Kumar",
            actor_id="RN-104",
            actor_name="Priya Sharma",
            actor_role="Nurse",
            summary="Flagged rapid eGFR decline and active NSAID usage for physician review.",
            reason="Rapid Progression",
            clinical_notes="Verified medication list with patient during triage call.",
            timestamp=now - timedelta(hours=4, minutes=30),
        ),
        ClinicalActivityLog(
            event_type="Doctor Signed Off",
            patient_id="NP-PT-00040",
            patient_name="Rajesh Kumar",
            actor_id="DR-208",
            actor_name="Dr. Arjun Mehta",
            actor_role="Doctor",
            summary="Approved renal-protective therapy plan and scheduled 14-day repeat labs.",
            reason=None,
            clinical_notes="Discussed discontinuation of OTC ibuprofen.",
            timestamp=now - timedelta(hours=3),
        ),
        ClinicalActivityLog(
            event_type="Shift Handover Note",
            patient_id="NP-PT-00077",
            patient_name="Meenakshi Sundaram",
            actor_id="RN-104",
            actor_name="Priya Sharma",
            actor_role="Nurse",
            summary="Handover: Blood pressure trending 138/86 mmHg; awaiting physician confirmation.",
            reason=None,
            clinical_notes="No edema or acute symptoms reported.",
            timestamp=now - timedelta(hours=1, minutes=45),
        ),
        ClinicalActivityLog(
            event_type="Doctor Signed Off",
            patient_id="NP-PT-00012",
            patient_name="Ashish Joshi",
            actor_id="DR-208",
            actor_name="Dr. Arjun Mehta",
            actor_role="Doctor",
            summary="Reviewed elevated risk score and ordered urine albumin-to-creatinine check.",
            reason=None,
            clinical_notes="Follow-up visit confirmed for next month.",
            timestamp=now - timedelta(minutes=35),
        ),
    ]
    db.add_all(samples)
    db.commit()
    return len(samples)


def _build_unified_logs(db: Session, patient_id: Optional[str], limit: int) -> List[UnifiedActivityLogItem]:
    patients = {p.patient_id: p for p in db.query(PatientRecord).all()}

    def p_name(pid: str) -> str:
        p = patients.get(pid)
        if p:
            return p.patient_name or get_default_patient_name(p.patient_id, p.is_female)
        return get_default_patient_name(pid, True)

    combined: List[UnifiedActivityLogItem] = []

    # 1. Decision audit records (Approve / Override / Reject)
    aq = db.query(AuditLogEntry)
    if patient_id:
        aq = aq.filter(AuditLogEntry.patient_id == patient_id)
    for e in aq.all():
        actor_id, actor_name, actor_role = _parse_actor_stamp(e.actor_nurse_id)
        label = (
            "Action Approved"
            if e.new_status == "APPROVED"
            else "Action Overridden"
            if e.new_status == "OVERRIDDEN"
            else "Action Rejected"
            if e.new_status == "REJECTED"
            else f"Status {e.new_status}"
        )
        combined.append(
            UnifiedActivityLogItem(
                id=f"decision-{e.id}",
                event_type=label,
                patient_id=e.patient_id,
                patient_name=p_name(e.patient_id),
                actor_id=actor_id,
                actor_name=actor_name,
                actor_role=actor_role,
                summary=f"{e.action_id}: {e.previous_status} -> {e.new_status}",
                reason=e.override_reason,
                clinical_notes=e.notes,
                timestamp=e.timestamp,
            )
        )

    # 2. Shift Handover Notes
    nq = db.query(PatientNoteRecord)
    if patient_id:
        nq = nq.filter(PatientNoteRecord.patient_id == patient_id)
    for n in nq.all():
        combined.append(
            UnifiedActivityLogItem(
                id=f"note-{n.id}",
                event_type="Shift Handover Note",
                patient_id=n.patient_id,
                patient_name=p_name(n.patient_id),
                actor_id=n.entered_by_id,
                actor_name=n.entered_by_name,
                actor_role=n.entered_by_role,
                summary=n.note_text,
                reason=None,
                clinical_notes=n.note_text,
                timestamp=n.created_at,
            )
        )

    # 3. Patients created by clinicians
    for p in patients.values():
        if patient_id and p.patient_id != patient_id:
            continue
        if p.entered_at and p.entered_by_name:
            combined.append(
                UnifiedActivityLogItem(
                    id=f"created-{p.patient_id}",
                    event_type="Patient Created",
                    patient_id=p.patient_id,
                    patient_name=p_name(p.patient_id),
                    actor_id=p.entered_by_id or "RN-104",
                    actor_name=p.entered_by_name,
                    actor_role=p.entered_by_role or "Nurse",
                    summary=f"Registered {p_name(p.patient_id)} ({p.kdigo_g_stage}/{p.kdigo_a_stage}).",
                    reason=None,
                    clinical_notes=None,
                    timestamp=p.entered_at,
                )
            )

    # 4. Seeded / additional activity logs
    cq = db.query(ClinicalActivityLog)
    if patient_id:
        cq = cq.filter(ClinicalActivityLog.patient_id == patient_id)
    for c in cq.all():
        combined.append(
            UnifiedActivityLogItem(
                id=f"act-{c.id}",
                event_type=c.event_type,
                patient_id=c.patient_id,
                patient_name=c.patient_name or p_name(c.patient_id),
                actor_id=c.actor_id,
                actor_name=c.actor_name,
                actor_role=c.actor_role,
                summary=c.summary,
                reason=c.reason,
                clinical_notes=c.clinical_notes,
                timestamp=c.timestamp,
            )
        )

    def _sort_key(item: UnifiedActivityLogItem) -> float:
        ts = item.timestamp
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        return ts.timestamp()

    combined.sort(key=_sort_key, reverse=True)
    return combined[:limit]


@router.get("/audit", response_model=List[AuditLogItem])
def get_audit_trail(
    patient_id: Optional[str] = Query(None),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    """Returns immutable chronological audit history of all Nurse/Doctor decisions."""
    query = db.query(AuditLogEntry)
    if patient_id:
        query = query.filter(AuditLogEntry.patient_id == patient_id)
    entries = query.order_by(desc(AuditLogEntry.timestamp), desc(AuditLogEntry.id)).limit(limit).all()

    return [
        AuditLogItem(
            id=e.id,
            action_id=e.action_id,
            patient_id=e.patient_id,
            previous_status=e.previous_status,
            new_status=e.new_status,
            actor_nurse_id=e.actor_nurse_id,
            override_reason=e.override_reason,
            notes=e.notes,
            timestamp=e.timestamp,
        )
        for e in entries
    ]


@router.get("/audit/activity", response_model=List[UnifiedActivityLogItem])
def get_unified_activity_logs(
    patient_id: Optional[str] = Query(None),
    limit: int = Query(200, ge=1, le=500),
    db: Session = Depends(get_db),
):
    """Unified chronological feed combining decisions, patient creation, lab entries & handover notes."""
    return _build_unified_logs(db, patient_id=patient_id, limit=limit)


@alias_router.get("/audit-logs", response_model=List[UnifiedActivityLogItem])
def get_unified_audit_logs_alias(
    patient_id: Optional[str] = Query(None),
    limit: int = Query(200, ge=1, le=500),
    db: Session = Depends(get_db),
):
    return _build_unified_logs(db, patient_id=patient_id, limit=limit)
