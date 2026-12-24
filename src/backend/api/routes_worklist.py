"""Worklist, Patient Detail, KPIs, and Lab Ingestion Routes."""

from __future__ import annotations

import json
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc
from sqlalchemy.orm import Session

from src.backend.api.routes_auth import get_optional_clinician
from src.backend.database import ClinicalActionRecord, PatientRecord, get_db
from src.backend.patient_meta import compute_next_followup, get_default_allergies, get_default_patient_name
from src.backend.schemas import (
    ActionSummary,
    DashboardMetricsResponse,
    LabIngestEvent,
    NewPatientRequest,
    PatientDetailResponse,
    WorklistItem,
)
from src.backend.services import create_and_score_new_patient, get_dashboard_metrics, ingest_lab_event

router = APIRouter(prefix="/api/v1", tags=["Worklist & Patients"])


def _resolve_allergies(p: PatientRecord) -> List[str]:
    if p.allergies_json is not None:
        try:
            parsed = json.loads(p.allergies_json)
            if isinstance(parsed, list):
                return [str(x) for x in parsed if str(x).strip()]
        except Exception:
            pass
    return get_default_allergies(p.patient_id)


def _resolve_name(p: PatientRecord) -> str:
    return p.patient_name or get_default_patient_name(p.patient_id, p.is_female)


def _to_worklist_item(db: Session, p: PatientRecord) -> WorklistItem:
    pending_cnt = (
        db.query(ClinicalActionRecord)
        .filter(
            ClinicalActionRecord.patient_id == p.patient_id,
            ClinicalActionRecord.status == "PENDING_REVIEW",
        )
        .count()
    )
    return WorklistItem(
        patient_id=p.patient_id,
        patient_name=_resolve_name(p),
        age=p.age,
        sex=p.sex,
        latest_egfr=p.latest_egfr,
        egfr_slope=p.egfr_slope,
        latest_uacr=p.latest_uacr,
        kdigo_g_stage=p.kdigo_g_stage,
        kdigo_a_stage=p.kdigo_a_stage,
        xgb_risk_prob=p.xgb_risk_prob,
        kfre_5yr_prob=p.kfre_5yr_prob,
        risk_tier=p.risk_tier,
        is_rapid_progressor=p.is_rapid_progressor,
        pending_actions_count=pending_cnt,
        allergies=_resolve_allergies(p),
        updated_at=p.updated_at,
    )


@router.get("/metrics/summary", response_model=DashboardMetricsResponse)
def get_summary_metrics(db: Session = Depends(get_db)):
    """Returns live cohort KPIs, HIL approval counts, and XGBoost vs KFRE benchmark stats."""
    return get_dashboard_metrics(db)


@router.get("/worklist", response_model=List[WorklistItem])
def get_ranked_worklist(
    risk_tier: Optional[str] = Query(None, description="Filter by CRITICAL, HIGH, MODERATE, LOW"),
    rapid_only: bool = Query(False, description="Only show KDIGO rapid progressors (>5 mL/min/yr loss)"),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    """Returns prioritized nurse triage queue ordered by calibrated XGBoost risk score."""
    query = db.query(PatientRecord)
    if risk_tier:
        query = query.filter(PatientRecord.risk_tier == risk_tier.upper())
    if rapid_only:
        query = query.filter(PatientRecord.is_rapid_progressor == True)

    patients = query.order_by(desc(PatientRecord.xgb_risk_prob)).limit(limit).all()
    return [_to_worklist_item(db, p) for p in patients]


@router.get("/patients/{patient_id}", response_model=PatientDetailResponse)
def get_patient_detail(patient_id: str, db: Session = Depends(get_db)):
    """Returns longitudinal lab chart data, TreeSHAP drivers, KDIGO RAG citations & HIL actions."""
    p = db.get(PatientRecord, patient_id)
    if p is None:
        raise HTTPException(status_code=404, detail=f"Patient {patient_id} not found")

    bundle = json.loads(p.triage_bundle_json)
    lab_history = json.loads(p.labs_history_json)
    medications = json.loads(p.medications_json or "[]")
    actions = (
        db.query(ClinicalActionRecord)
        .filter(ClinicalActionRecord.patient_id == patient_id)
        .all()
    )

    return PatientDetailResponse(
        patient_id=p.patient_id,
        patient_name=_resolve_name(p),
        age=p.age,
        sex=p.sex,
        bmi=p.bmi,
        has_diabetes=p.has_diabetes,
        has_hypertension=p.has_hypertension,
        prior_aki=p.prior_aki,
        allergies=_resolve_allergies(p),
        entered_by_id=p.entered_by_id,
        entered_by_name=p.entered_by_name,
        entered_by_role=p.entered_by_role,
        entered_at=p.entered_at,
        next_followup_label=compute_next_followup(p.risk_tier, [a.status for a in actions]),
        risk_tier=p.risk_tier,
        xgb_risk_prob=p.xgb_risk_prob,
        kfre_5yr_prob=p.kfre_5yr_prob,
        trend_report=bundle["trend_report"],
        kfre_result=bundle["kfre_result"],
        shap_explanation=bundle["shap_explanation"],
        citations=bundle["guardrail_evaluation"]["citations"],
        lab_history=lab_history,
        medications=medications,
        actions=[
            ActionSummary(
                action_id=a.action_id,
                patient_id=a.patient_id,
                priority=a.priority,
                action_title=a.action_title,
                rationale=a.rationale,
                kdigo_citation=a.kdigo_citation,
                status=a.status,
                hil_approval_required=a.hil_approval_required,
                nurse_id=a.nurse_id,
                override_reason=a.override_reason,
                nurse_notes=a.nurse_notes,
                created_at=a.created_at,
                reviewed_at=a.reviewed_at,
            )
            for a in actions
        ],
    )


@router.post("/patients", response_model=WorklistItem)
def register_and_triage_patient(
    payload: NewPatientRequest,
    claims: Optional[dict] = Depends(get_optional_clinician),
    db: Session = Depends(get_db),
):
    """Creates and scores a custom patient live through the clinical pipeline."""
    p = create_and_score_new_patient(db, payload, entered_by=claims)
    return _to_worklist_item(db, p)


@router.post("/ingest/lab", response_model=WorklistItem)
def ingest_new_lab_observation(event: LabIngestEvent, db: Session = Depends(get_db)):
    """Simulates event-driven lab arrival (Kafka consumer endpoint), re-scoring patient & queuing HIL actions."""
    try:
        p = ingest_lab_event(db, event)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return _to_worklist_item(db, p)
