"""Backend Service Layer: Worklist Seeding, Event Ingestion, KPIs & HIL State Machine."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List
import pandas as pd
from sqlalchemy.orm import Session

from src.agents.feature_selection_agent import PatientTriageBundle, run_agentic_triage
from src.agents.lab_trend_agent import calculate_egfr_ckd_epi_2021, classify_kdigo_a_stage, classify_kdigo_g_stage
from src.backend.database import AuditLogEntry, ClinicalActionRecord, PatientRecord
from src.backend.patient_meta import get_default_allergies, get_default_patient_name
from src.backend.schemas import DashboardMetricsResponse, LabIngestEvent, NewPatientRequest, NurseDecisionRequest
from src.models.registry import load_trained_model


def upsert_triage_bundle(
    db: Session,
    bundle: PatientTriageBundle,
    patient_meta: Dict[str, Any],
    lab_history: List[Dict[str, Any]],
    medications: List[Dict[str, Any]],
) -> PatientRecord:
    """Persists or updates a patient's risk profile, medications, and HIL-gated actions."""
    trend = bundle.trend_report
    slope = (
        trend.longitudinal_metrics.egfr_slope_annualized
        if trend.longitudinal_metrics is not None
        else 0.0
    )

    existing = db.get(PatientRecord, bundle.patient_id)
    default_name = str(patient_meta.get("patient_name") or get_default_patient_name(bundle.patient_id, bool(patient_meta["is_female"])))
    default_allergies = patient_meta.get("allergies")
    if default_allergies is None:
        default_allergies = get_default_allergies(bundle.patient_id)
    if existing is None:
        record = PatientRecord(
            patient_id=bundle.patient_id,
            patient_name=default_name,
            allergies_json=json.dumps(list(default_allergies)),
            entered_by_id=patient_meta.get("entered_by_id"),
            entered_by_name=patient_meta.get("entered_by_name"),
            entered_by_role=patient_meta.get("entered_by_role"),
            entered_at=patient_meta.get("entered_at"),
            age=int(patient_meta["age"]),
            sex=str(patient_meta["sex"]),
            is_female=bool(patient_meta["is_female"]),
            bmi=float(patient_meta.get("bmi", 27.5)),
            has_diabetes=bool(patient_meta.get("has_diabetes", False)),
            has_hypertension=bool(patient_meta.get("has_hypertension", False)),
            prior_aki=bool(patient_meta.get("prior_aki", False)),
            latest_egfr=float(trend.latest_egfr),
            egfr_slope=float(slope),
            latest_uacr=float(trend.latest_uacr if trend.latest_uacr is not None else 0.0),
            kdigo_g_stage=trend.latest_g_stage.value,
            kdigo_a_stage=trend.latest_a_stage.value,
            xgb_risk_prob=float(bundle.xgb_risk_prob),
            kfre_5yr_prob=float(bundle.kfre_result.risk_5yr_prob),
            risk_tier=bundle.risk_tier,
            is_rapid_progressor=bool(trend.is_rapid_progressor),
            triage_bundle_json=bundle.model_dump_json(),
            labs_history_json=json.dumps(lab_history, default=str),
            medications_json=json.dumps(medications, default=str),
            updated_at=datetime.now(timezone.utc),
        )
        db.add(record)
    else:
        existing.latest_egfr = float(trend.latest_egfr)
        existing.egfr_slope = float(slope)
        existing.latest_uacr = float(trend.latest_uacr if trend.latest_uacr is not None else 0.0)
        existing.kdigo_g_stage = trend.latest_g_stage.value
        existing.kdigo_a_stage = trend.latest_a_stage.value
        existing.xgb_risk_prob = float(bundle.xgb_risk_prob)
        existing.kfre_5yr_prob = float(bundle.kfre_result.risk_5yr_prob)
        existing.risk_tier = bundle.risk_tier
        existing.is_rapid_progressor = bool(trend.is_rapid_progressor)
        existing.triage_bundle_json = bundle.model_dump_json()
        existing.labs_history_json = json.dumps(lab_history, default=str)
        existing.medications_json = json.dumps(medications, default=str)
        existing.updated_at=datetime.now(timezone.utc)
        record = existing

    # Action upsert: preserve reviewed nurse decisions; update pending rationales or queue new rules
    for act in bundle.guardrail_evaluation.proposed_actions:
        existing_act = db.get(ClinicalActionRecord, act.action_id)
        if existing_act is None:
            db.add(
                ClinicalActionRecord(
                    action_id=act.action_id,
                    patient_id=bundle.patient_id,
                    priority=act.priority,
                    action_title=act.action_title,
                    rationale=act.rationale,
                    kdigo_citation=act.kdigo_citation,
                    status="PENDING_REVIEW",
                    hil_approval_required=True,
                )
            )
        elif existing_act.status == "PENDING_REVIEW":
            existing_act.priority = act.priority
            existing_act.rationale = act.rationale

    db.commit()
    db.refresh(record)
    return record


REPO_ROOT = Path(__file__).resolve().parents[2]


def _ensure_raw_cohort_files(raw_path: Path) -> bool:
    """Checks for required synthetic cohort parquet files; auto-generates if missing."""
    required = ("patients.parquet", "longitudinal_labs.parquet", "claims_medications.parquet")
    if all((raw_path / name).exists() for name in required):
        return True
    print(f"[INFO] Missing cohort parquet files in {raw_path}; auto-generating synthetic cohort...")
    try:
        from src.ingestion.synthetic_generator import generate_and_save_dataset

        raw_path.mkdir(parents=True, exist_ok=True)
        generate_and_save_dataset(output_dir=str(raw_path), n_patients=200)
        return all((raw_path / name).exists() for name in required)
    except Exception as exc:
        print(f"[ERROR] Auto-bootstrap synthetic cohort generation failed: {exc}")
        return False


def seed_worklist_from_parquet(
    db: Session,
    raw_dir: str | Path | None = None,
    limit: int = 50,
) -> int:
    """Seeds initial patient worklist from generated cohort (only if DB is empty)."""
    if db.query(PatientRecord).count() > 0:
        return 0

    raw_path = Path(raw_dir) if raw_dir is not None else (REPO_ROOT / "data" / "raw")
    if not _ensure_raw_cohort_files(raw_path):
        print(f"[WARN] Could not seed worklist: cohort files unavailable at {raw_path}")
        return 0

    pts_file = raw_path / "patients.parquet"
    pts_df = pd.read_parquet(pts_file)
    labs_df = pd.read_parquet(raw_path / "longitudinal_labs.parquet")
    meds_df = pd.read_parquet(raw_path / "claims_medications.parquet")

    rapid = pts_df[pts_df["phenotype_ground_truth"] == "RAPID_PROGRESSOR"].head(max(1, limit // 2))
    others = pts_df[pts_df["phenotype_ground_truth"] != "RAPID_PROGRESSOR"].head(limit - len(rapid))
    subset = pd.concat([rapid, others]).drop_duplicates("patient_id")

    if "NP-PT-00077" not in set(subset["patient_id"]) and "NP-PT-00077" in set(pts_df["patient_id"]):
        star = pts_df[pts_df["patient_id"] == "NP-PT-00077"]
        subset = pd.concat([star, subset.iloc[:-1]]).drop_duplicates("patient_id")

    model = load_trained_model()
    labs_grouped = {pid: grp for pid, grp in labs_df.groupby("patient_id")}
    meds_grouped = {pid: grp for pid, grp in meds_df.groupby("patient_id")}

    count = 0
    for _, row in subset.iterrows():
        pid = str(row["patient_id"])
        p_labs_df = labs_grouped.get(pid)
        if p_labs_df is None or len(p_labs_df) < 2:
            continue
        p_labs = p_labs_df.sort_values("measurement_date").to_dict("records")
        p_meds = meds_grouped[pid].to_dict("records") if pid in meds_grouped else []
        p_dict = row.to_dict()

        bundle = run_agentic_triage(
            patient_id=pid,
            patient_row=p_dict,
            lab_history=p_labs,
            medications=p_meds,
            model=model,
        )
        upsert_triage_bundle(db, bundle, p_dict, p_labs, p_meds)
        count += 1

    return count


def ingest_lab_event(db: Session, event: LabIngestEvent) -> PatientRecord:
    """Processes a newly streamed lab observation, preserving BMI and active medications."""
    record = db.get(PatientRecord, event.patient_id)
    if record is None:
        raise KeyError(f"Patient {event.patient_id} not found in NephroPulse registry.")

    lab_history: List[Dict[str, Any]] = json.loads(record.labs_history_json)
    medications: List[Dict[str, Any]] = json.loads(record.medications_json or "[]")

    egfr_val = calculate_egfr_ckd_epi_2021(
        serum_creatinine=event.serum_creatinine,
        age=record.age,
        is_female=record.is_female,
    )
    first_dt = pd.to_datetime(lab_history[0]["measurement_date"])
    new_dt = pd.to_datetime(event.measurement_date)
    day_offset = max(0, int((new_dt - first_dt).days))

    lab_history.append({
        "lab_event_id": f"EVT-{event.patient_id}-{len(lab_history)+1:02d}",
        "patient_id": event.patient_id,
        "visit_index": len(lab_history) + 1,
        "measurement_date": event.measurement_date,
        "day_offset": day_offset,
        "serum_creatinine": event.serum_creatinine,
        "egfr_calculated": egfr_val,
        "uacr": event.uacr,
        "kdigo_g_stage": classify_kdigo_g_stage(egfr_val).value,
        "kdigo_a_stage": classify_kdigo_a_stage(event.uacr).value,
        "systolic_bp": event.systolic_bp,
        "diastolic_bp": event.diastolic_bp,
        "hba1c": event.hba1c,
        "bun": lab_history[-1].get("bun", 15.0),
        "hemoglobin": lab_history[-1].get("hemoglobin", 13.5),
        "potassium": event.potassium if event.potassium is not None else lab_history[-1].get("potassium", 4.2),
        "sodium": lab_history[-1].get("sodium", 139.0),
    })

    patient_meta = {
        "patient_id": record.patient_id,
        "age": record.age,
        "sex": record.sex,
        "is_female": record.is_female,
        "bmi": record.bmi,
        "has_diabetes": record.has_diabetes,
        "has_hypertension": record.has_hypertension,
        "prior_aki": record.prior_aki,
        "phenotype_ground_truth": "UNKNOWN",
    }

    bundle = run_agentic_triage(
        patient_id=record.patient_id,
        patient_row=patient_meta,
        lab_history=lab_history,
        medications=medications,
    )
    return upsert_triage_bundle(db, bundle, patient_meta, lab_history, medications)


def create_and_score_new_patient(
    db: Session,
    req: NewPatientRequest,
    entered_by: Dict[str, Any] | None = None,
) -> PatientRecord:
    """Registers and triages a custom patient live through the full LangGraph + KDIGO pipeline."""
    pid = req.patient_id or f"NP-LIVE-{db.query(PatientRecord).count() + 1:04d}"
    sex = "F" if req.is_female else "M"
    clean_allergies = [a.strip() for a in (req.allergies or []) if a and a.strip()]
    patient_meta = {
        "patient_id": pid,
        "patient_name": (req.patient_name or "").strip() or get_default_patient_name(pid, req.is_female),
        "allergies": clean_allergies,
        "entered_by_id": entered_by.get("sub") if entered_by else "RN-104",
        "entered_by_name": entered_by.get("name") if entered_by else "Priya Sharma",
        "entered_by_role": entered_by.get("role") if entered_by else "Nurse",
        "entered_at": datetime.now(timezone.utc),
        "age": req.age,
        "sex": sex,
        "is_female": req.is_female,
        "bmi": req.bmi,
        "has_diabetes": req.has_diabetes,
        "has_hypertension": req.has_hypertension,
        "prior_aki": req.prior_aki,
        "phenotype_ground_truth": "LIVE_SUBMISSION",
    }

    sorted_pts = sorted(req.labs, key=lambda x: x.measurement_date)
    first_dt = pd.to_datetime(sorted_pts[0].measurement_date)
    lab_history: List[Dict[str, Any]] = []
    for idx, pt in enumerate(sorted_pts, start=1):
        egfr_val = calculate_egfr_ckd_epi_2021(pt.serum_creatinine, req.age, req.is_female)
        day_offset = max(0, int((pd.to_datetime(pt.measurement_date) - first_dt).days))
        lab_history.append({
            "lab_event_id": f"EVT-{pid}-{idx:02d}",
            "patient_id": pid,
            "visit_index": idx,
            "measurement_date": pt.measurement_date,
            "day_offset": day_offset,
            "serum_creatinine": pt.serum_creatinine,
            "egfr_calculated": egfr_val,
            "uacr": pt.uacr,
            "kdigo_g_stage": classify_kdigo_g_stage(egfr_val).value,
            "kdigo_a_stage": classify_kdigo_a_stage(pt.uacr).value,
            "systolic_bp": pt.systolic_bp,
            "diastolic_bp": pt.diastolic_bp,
            "hba1c": pt.hba1c,
            "bun": 16.0,
            "hemoglobin": 13.4,
            "potassium": pt.potassium,
            "sodium": 139.0,
        })

    meds: List[Dict[str, Any]] = []
    start_iso = sorted_pts[0].measurement_date
    if req.active_nsaid:
        meds.append({"patient_id": pid, "medication_name": "Ibuprofen", "category": "NEPHROTOXIC_NSAID", "is_active": True, "prescribed_date": start_iso})
    if req.active_raas:
        meds.append({"patient_id": pid, "medication_name": "Lisinopril", "category": "RENAL_PROTECTIVE_RAAS", "is_active": True, "prescribed_date": start_iso})
    if req.active_sglt2i:
        meds.append({"patient_id": pid, "medication_name": "Empagliflozin", "category": "RENAL_PROTECTIVE_SGLT2I", "is_active": True, "prescribed_date": start_iso})

    bundle = run_agentic_triage(
        patient_id=pid,
        patient_row=patient_meta,
        lab_history=lab_history,
        medications=meds,
    )
    return upsert_triage_bundle(db, bundle, patient_meta, lab_history, meds)


def apply_nurse_decision(
    db: Session,
    action_id: str,
    req: NurseDecisionRequest,
) -> tuple[ClinicalActionRecord, AuditLogEntry]:
    """Transitions a clinical action state upon explicit Nurse HIL approval/override/rejection."""
    action = db.get(ClinicalActionRecord, action_id)
    if action is None:
        raise KeyError(f"Action {action_id} not found.")

    prev_status = action.status
    now = datetime.now(timezone.utc)

    action.status = req.decision.value
    action.nurse_id = req.nurse_id
    action.override_reason = req.override_reason
    action.nurse_notes = req.notes
    action.reviewed_at = now

    audit = AuditLogEntry(
        action_id=action.action_id,
        patient_id=action.patient_id,
        previous_status=prev_status,
        new_status=req.decision.value,
        actor_nurse_id=req.nurse_id,
        override_reason=req.override_reason,
        notes=req.notes,
        timestamp=now,
    )
    db.add(audit)
    db.commit()
    db.refresh(action)
    db.refresh(audit)
    return action, audit


def get_dashboard_metrics(db: Session) -> DashboardMetricsResponse:
    """Computes live clinical & HIL operational KPIs alongside saved ML benchmark stats."""
    all_pts = db.query(PatientRecord).all()
    total_pts = len(all_pts)
    rapid_cnt = sum(1 for p in all_pts if p.is_rapid_progressor)
    early_silent_cnt = sum(1 for p in all_pts if p.is_rapid_progressor and p.kdigo_g_stage in ("G1", "G2"))
    crit_high_cnt = sum(1 for p in all_pts if p.risk_tier in ("CRITICAL", "HIGH"))

    pending_cnt = db.query(ClinicalActionRecord).filter(ClinicalActionRecord.status == "PENDING_REVIEW").count()
    approved_cnt = db.query(ClinicalActionRecord).filter(ClinicalActionRecord.status == "APPROVED").count()
    overridden_cnt = db.query(ClinicalActionRecord).filter(ClinicalActionRecord.status == "OVERRIDDEN").count()
    rejected_cnt = db.query(ClinicalActionRecord).filter(ClinicalActionRecord.status == "REJECTED").count()

    bench_path = Path("models/artifacts/benchmark_report.json")
    bench_data: Dict[str, Any] = {}
    if bench_path.exists():
        with open(bench_path, "r", encoding="utf-8") as f:
            bench_data = json.load(f)

    return DashboardMetricsResponse(
        total_patients=total_pts,
        rapid_progressors=rapid_cnt,
        early_stage_silent_progressors=early_silent_cnt,
        critical_or_high_risk=crit_high_cnt,
        pending_actions=pending_cnt,
        approved_actions=approved_cnt,
        overridden_actions=overridden_cnt,
        rejected_actions=rejected_cnt,
        model_benchmark=bench_data,
    )
