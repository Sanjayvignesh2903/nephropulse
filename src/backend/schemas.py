"""Pydantic v2 API Schemas for the NephroPulse HIL Workbench."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, model_validator


class HILDecisionEnum(str, Enum):
    APPROVED = "APPROVED"
    OVERRIDDEN = "OVERRIDDEN"
    REJECTED = "REJECTED"


class ActionSummary(BaseModel):
    action_id: str
    patient_id: str
    priority: str
    action_title: str
    rationale: str
    kdigo_citation: str
    status: str
    hil_approval_required: bool
    nurse_id: Optional[str] = None
    override_reason: Optional[str] = None
    nurse_notes: Optional[str] = None
    created_at: datetime
    reviewed_at: Optional[datetime] = None


class WorklistItem(BaseModel):
    patient_id: str
    patient_name: Optional[str] = None
    age: int
    sex: str
    latest_egfr: float
    egfr_slope: float
    latest_uacr: float
    kdigo_g_stage: str
    kdigo_a_stage: str
    xgb_risk_prob: float
    kfre_5yr_prob: float
    risk_tier: str
    is_rapid_progressor: bool
    pending_actions_count: int
    allergies: List[str] = Field(default_factory=list)
    updated_at: datetime


class PatientDetailResponse(BaseModel):
    patient_id: str
    patient_name: Optional[str] = None
    age: int
    sex: str
    bmi: float
    has_diabetes: bool
    has_hypertension: bool
    prior_aki: bool
    allergies: List[str] = Field(default_factory=list)
    entered_by_id: Optional[str] = None
    entered_by_name: Optional[str] = None
    entered_by_role: Optional[str] = None
    entered_at: Optional[datetime] = None
    next_followup_label: str = "Unscheduled"
    risk_tier: str
    xgb_risk_prob: float
    kfre_5yr_prob: float
    trend_report: Dict[str, Any]
    kfre_result: Dict[str, Any]
    shap_explanation: Dict[str, Any]
    citations: List[Dict[str, Any]]
    lab_history: List[Dict[str, Any]]
    medications: List[Dict[str, Any]]
    actions: List[ActionSummary]


class NurseDecisionRequest(BaseModel):
    decision: HILDecisionEnum
    nurse_id: str = Field(..., min_length=2, max_length=64, description="Authenticated nurse identifier")
    override_reason: Optional[str] = Field(None, max_length=128, description="e.g., Acute Dehydration, Already on SGLT2i")
    notes: Optional[str] = Field(None, max_length=1000)

    @model_validator(mode="after")
    def require_reason_for_override_or_reject(self):
        if self.decision in (HILDecisionEnum.OVERRIDDEN, HILDecisionEnum.REJECTED):
            if not (self.override_reason and self.override_reason.strip()) and not (self.notes and self.notes.strip()):
                raise ValueError("override_reason or clinical notes are required when OVERRIDDEN or REJECTED.")
        return self


class NurseDecisionResponse(BaseModel):
    action: ActionSummary
    audit_log_id: int
    message: str


class AuditLogItem(BaseModel):
    id: int
    action_id: str
    patient_id: str
    previous_status: str
    new_status: str
    actor_nurse_id: str
    override_reason: Optional[str] = None
    notes: Optional[str] = None
    timestamp: datetime


class LabIngestEvent(BaseModel):
    patient_id: str
    measurement_date: str = Field(..., description="ISO date YYYY-MM-DD")
    serum_creatinine: float = Field(..., gt=0.0, le=25.0)
    uacr: float = Field(..., ge=0.0, le=20000.0)
    systolic_bp: int = Field(125, ge=70, le=260)
    diastolic_bp: int = Field(80, ge=40, le=160)
    hba1c: float = Field(5.8, ge=3.5, le=20.0)
    potassium: Optional[float] = Field(None, ge=2.0, le=9.0)


class NewLabPoint(BaseModel):
    measurement_date: str
    serum_creatinine: float = Field(..., gt=0.0, le=25.0)
    uacr: float = Field(..., ge=0.0, le=20000.0)
    systolic_bp: int = Field(128, ge=70, le=260)
    diastolic_bp: int = Field(82, ge=40, le=160)
    hba1c: float = Field(6.0, ge=3.5, le=20.0)
    potassium: float = Field(4.2, ge=2.0, le=9.0)


class NewPatientRequest(BaseModel):
    patient_id: Optional[str] = None
    patient_name: Optional[str] = Field(None, max_length=128)
    age: int = Field(..., ge=18, le=110)
    is_female: bool
    bmi: float = Field(27.5, ge=12.0, le=70.0)
    has_diabetes: bool = False
    has_hypertension: bool = False
    prior_aki: bool = False
    allergies: List[str] = Field(default_factory=list)
    active_nsaid: bool = False
    active_raas: bool = False
    active_sglt2i: bool = False
    labs: List[NewLabPoint] = Field(..., min_length=2)


class ActionQueueItem(BaseModel):
    action_id: str
    patient_id: str
    patient_name: str
    kdigo_g_stage: str
    kdigo_a_stage: str
    egfr_slope: float
    risk_tier: str
    priority: str
    action_title: str
    rationale: str
    kdigo_citation: str
    status: str
    hil_approval_required: bool
    nurse_id: Optional[str] = None
    role_signoff: Optional[str] = None
    override_reason: Optional[str] = None
    nurse_notes: Optional[str] = None
    created_at: datetime
    reviewed_at: Optional[datetime] = None


class ActionQueueResponse(BaseModel):
    items: List[ActionQueueItem]
    pending_count: int
    approved_count: int
    overridden_rejected_count: int
    all_count: int


class DashboardMetricsResponse(BaseModel):
    total_patients: int
    rapid_progressors: int
    early_stage_silent_progressors: int
    critical_or_high_risk: int
    pending_actions: int
    approved_actions: int
    overridden_actions: int
    rejected_actions: int
    model_benchmark: Dict[str, Any]
