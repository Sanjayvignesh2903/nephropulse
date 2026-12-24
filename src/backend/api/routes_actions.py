"""Care Action Review & Centralized Queue Routes."""

from __future__ import annotations

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from src.backend.api.routes_auth import get_optional_clinician
from src.backend.database import ClinicalActionRecord, PatientRecord, get_db
from src.backend.patient_meta import get_default_patient_name, resolve_clinician_role_label
from src.backend.schemas import (
    ActionQueueItem,
    ActionQueueResponse,
    ActionSummary,
    NurseDecisionRequest,
    NurseDecisionResponse,
)
from src.backend.services import apply_nurse_decision

router = APIRouter(prefix="/api/v1/actions", tags=["Care Action Review"])

PRIORITY_RANK = {
    "CRITICAL": 0,
    "HIGH": 1,
    "MODERATE": 2,
    "ROUTINE": 3,
}


@router.get("/queue", response_model=ActionQueueResponse)
def get_care_review_queue(db: Session = Depends(get_db)):
    """Returns centralized care review queue across all patients with exact counts."""
    patients = {p.patient_id: p for p in db.query(PatientRecord).all()}
    actions = db.query(ClinicalActionRecord).all()

    items: List[ActionQueueItem] = []
    pending_count = 0
    approved_count = 0
    overridden_rejected_count = 0

    for a in actions:
        if a.status == "PENDING_REVIEW":
            pending_count += 1
        elif a.status == "APPROVED":
            approved_count += 1
        elif a.status in ("OVERRIDDEN", "REJECTED"):
            overridden_rejected_count += 1

        p = patients.get(a.patient_id)
        p_name = (
            p.patient_name or get_default_patient_name(p.patient_id, p.is_female)
            if p
            else get_default_patient_name(a.patient_id, True)
        )
        items.append(
            ActionQueueItem(
                action_id=a.action_id,
                patient_id=a.patient_id,
                patient_name=p_name,
                kdigo_g_stage=p.kdigo_g_stage if p else "—",
                kdigo_a_stage=p.kdigo_a_stage if p else "—",
                egfr_slope=p.egfr_slope if p else 0.0,
                risk_tier=p.risk_tier if p else "LOW",
                priority=a.priority,
                action_title=a.action_title,
                rationale=a.rationale,
                kdigo_citation=a.kdigo_citation,
                status=a.status,
                hil_approval_required=a.hil_approval_required,
                nurse_id=a.nurse_id,
                role_signoff=resolve_clinician_role_label(a.nurse_id) if a.status != "PENDING_REVIEW" else None,
                override_reason=a.override_reason,
                nurse_notes=a.nurse_notes,
                created_at=a.created_at,
                reviewed_at=a.reviewed_at,
            )
        )

    items.sort(
        key=lambda x: (
            0 if x.status == "PENDING_REVIEW" else 1,
            PRIORITY_RANK.get(x.priority, 9),
            x.egfr_slope,
        )
    )

    return ActionQueueResponse(
        items=items,
        pending_count=pending_count,
        approved_count=approved_count,
        overridden_rejected_count=overridden_rejected_count,
        all_count=len(items),
    )


@router.post("/{action_id}/decision", response_model=NurseDecisionResponse)
def submit_nurse_decision(
    action_id: str,
    payload: NurseDecisionRequest,
    claims: Optional[dict] = Depends(get_optional_clinician),
    db: Session = Depends(get_db),
):
    """Explicit Nurse/Doctor Approve / Override / Reject endpoint gated by review policy."""
    if claims:
        stamp = f"{claims['sub']} · {claims['name']} ({claims['role']})"
        payload = payload.model_copy(update={"nurse_id": stamp[:64]})

    try:
        action, audit = apply_nurse_decision(db, action_id, payload)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    return NurseDecisionResponse(
        action=ActionSummary(
            action_id=action.action_id,
            patient_id=action.patient_id,
            priority=action.priority,
            action_title=action.action_title,
            rationale=action.rationale,
            kdigo_citation=action.kdigo_citation,
            status=action.status,
            hil_approval_required=action.hil_approval_required,
            nurse_id=action.nurse_id,
            override_reason=action.override_reason,
            nurse_notes=action.nurse_notes,
            created_at=action.created_at,
            reviewed_at=action.reviewed_at,
        ),
        audit_log_id=audit.id,
        message=f"Action {action.action_id} marked {action.status} by {payload.nurse_id}.",
    )
