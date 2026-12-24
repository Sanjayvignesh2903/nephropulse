/**
 * Shapes checked against the live API on 23 Dec 2026.
 * Worklist `latest_uacr` is numeric in the captured payload; null stays allowed.
 * Lab rows include extra analytes the table does not require.
 * Holdout blocks and global SHAP stay open because the benchmark file is not a fixed schema.
 */

export type RiskTier = 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'LOW' | (string & {})
export type ActionStatus = 'PENDING_REVIEW' | 'APPROVED' | 'OVERRIDDEN' | 'REJECTED'
export type MedCategory = 'NEPHROTOXIC_NSAID' | 'RENAL_PROTECTIVE_RAAS' | 'RENAL_PROTECTIVE_SGLT2I'

export interface MetricsSummary {
  total_patients: number
  rapid_progressors: number
  early_stage_silent_progressors: number
  critical_or_high_risk: number
  pending_actions: number
  approved_actions: number
  overridden_actions: number
  rejected_actions: number
  model_benchmark: {
    cv_5fold_roc_auc_mean: number
    cv_5fold_pr_auc_mean: number
    xgboost_holdout: Record<string, unknown>
    kfre_4var_holdout: Record<string, unknown>
    top_global_shap_features: unknown
  }
}

export interface WorklistItem {
  patient_id: string
  patient_name?: string | null
  age: number
  sex: string
  latest_egfr: number
  egfr_slope: number
  latest_uacr: number | null
  kdigo_g_stage: string
  kdigo_a_stage: string
  xgb_risk_prob: number
  kfre_5yr_prob: number
  risk_tier: RiskTier
  is_rapid_progressor: boolean
  pending_actions_count: number
  allergies?: string[]
  updated_at: string
}

export interface ShapDriver {
  feature: string
  feature_value: number | string
  shap_value: number
  direction: string
}

export interface Citation {
  chunk_id: string
  title: string
  similarity_score: number
  excerpt: string
  recommended_order: string
}

export interface LabEvent {
  lab_event_id: string
  visit_index: number
  measurement_date: string
  serum_creatinine: number
  egfr_calculated: number
  uacr: number | null
  kdigo_g_stage: string
  kdigo_a_stage: string
  systolic_bp: number | null
  diastolic_bp: number | null
  hba1c: number | null
  potassium: number | null
  patient_id?: string
  day_offset?: number
  bun?: number | null
  hemoglobin?: number | null
  sodium?: number | null
}

export interface Medication {
  medication_name: string
  category: MedCategory | (string & {})
  is_active: boolean
  prescribed_date: string
  patient_id?: string
}

export interface HilAction {
  action_id: string
  patient_id: string
  priority: string
  action_title: string
  rationale: string
  kdigo_citation: string
  status: ActionStatus
  hil_approval_required: boolean
  nurse_id: string | null
  override_reason: string | null
  nurse_notes: string | null
  created_at: string
  reviewed_at: string | null
}

export interface LongitudinalMetrics {
  egfr_slope_annualized: number
  egfr_slope_method: string
  egfr_volatility_std: number
  uacr_slope_annualized: number | null
  observation_count?: number
  duration_days?: number
  duration_years?: number
  baseline_egfr?: number
  latest_egfr?: number
  total_egfr_change?: number
}

export interface PatientDetail {
  patient_id: string
  patient_name?: string | null
  age: number
  sex: string
  bmi: number
  has_diabetes: boolean
  has_hypertension: boolean
  prior_aki: boolean
  allergies?: string[]
  entered_by_id?: string | null
  entered_by_name?: string | null
  entered_by_role?: string | null
  entered_at?: string | null
  next_followup_label?: string
  risk_tier: RiskTier
  xgb_risk_prob: number
  kfre_5yr_prob: number
  trend_report: {
    latest_egfr: number
    latest_creatinine: number
    latest_g_stage: string
    latest_a_stage: string
    is_rapid_progressor: boolean
    acute_scr_spike: boolean
    kdigo_composite_risk: string
    clinical_alert_summary: string
    longitudinal_metrics: LongitudinalMetrics
    latest_measurement_date?: string
    latest_uacr?: number | null
    progression_category?: string
    baseline_egfr?: number
  }
  kfre_result: {
    risk_2yr_pct: number
    risk_5yr_pct: number
    kfre_tier: string
    risk_2yr_prob?: number
    risk_5yr_prob?: number
  }
  shap_explanation: {
    base_value_logit: number
    predicted_risk_prob: number
    top_risk_drivers: ShapDriver[]
    top_protective_drivers: ShapDriver[]
  }
  citations: Citation[]
  lab_history: LabEvent[]
  medications: Medication[]
  actions: HilAction[]
}

export interface AuditEntry {
  id: string | number
  action_id: string
  patient_id: string
  previous_status: ActionStatus
  new_status: ActionStatus
  actor_nurse_id: string
  override_reason: string | null
  notes: string | null
  timestamp: string
}

export interface NewLabInput {
  measurement_date: string
  serum_creatinine: number
  uacr: number | null
  systolic_bp: number
  diastolic_bp: number
  hba1c: number
  potassium: number | null
}

export interface NewPatientBody {
  patient_id?: string
  patient_name?: string
  age: number
  is_female: boolean
  bmi: number
  has_diabetes: boolean
  has_hypertension: boolean
  prior_aki: boolean
  allergies?: string[]
  active_nsaid: boolean
  active_raas: boolean
  active_sglt2i: boolean
  labs: NewLabInput[]
}

export interface ActionQueueItem {
  action_id: string
  patient_id: string
  patient_name: string
  kdigo_g_stage: string
  kdigo_a_stage: string
  egfr_slope: number
  risk_tier: RiskTier
  priority: string
  action_title: string
  rationale: string
  kdigo_citation: string
  status: ActionStatus
  hil_approval_required: boolean
  nurse_id: string | null
  role_signoff: string | null
  override_reason: string | null
  nurse_notes: string | null
  created_at: string
  reviewed_at: string | null
}

export interface ActionQueueResponse {
  items: ActionQueueItem[]
  pending_count: number
  approved_count: number
  overridden_rejected_count: number
  all_count: number
}

export interface ActivityLogEntry {
  id: string
  event_type: string
  patient_id: string
  patient_name: string
  actor_id: string
  actor_name: string
  actor_role: string
  summary: string
  reason: string | null
  clinical_notes: string | null
  timestamp: string
}

export interface LabIngestBody {
  patient_id: string
  measurement_date: string
  serum_creatinine: number
  uacr: number | null
  systolic_bp: number
  diastolic_bp: number
  hba1c: number
  potassium?: number | null
}

export interface DecisionBody {
  decision: 'APPROVED' | 'OVERRIDDEN' | 'REJECTED'
  nurse_id: string
  override_reason?: string
  notes?: string
}

export interface DecisionResponse {
  action: HilAction
  audit_log_id: number
  message: string
}

export interface HealthResponse {
  status: string
  service?: string
  version?: string
}
