"""Agentic Feature Selection & Triage Orchestration Workflow (LangGraph).

Orchestrates the end-to-end patient evaluation pipeline:
  1. validate_inputs -> verifies required longitudinal labs & demographic fields.
  2. lab_trend_and_kfre -> computes CKD-EPI 2021, KDIGO G/A stages, Theil-Sen slope & 4-var KFRE.
  3. score_risk_and_shap -> extracts 36 features, scores XGBoost model, and builds TreeSHAP waterfall.
  4. kdigo_rag_guardrails -> retrieves KDIGO 2024 RAG citations & builds HIL-gated nurse actions.

Uses LangGraph StateGraph when installed, with an equivalent deterministic state-machine
fallback so unit tests and API endpoints remain resilient across environments.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, TypedDict
import pandas as pd
from pydantic import BaseModel

from src.agents.lab_trend_agent import assess_patient_trend, PatientTrendReport
from src.agents.clinical_guardrail_agent import evaluate_clinical_guardrails, GuardrailEvaluation
from src.models.feature_pipeline import _extract_single_patient_features, get_feature_columns
from src.models.kfre_baseline import calculate_kfre_4var, KFREResult
from src.models.registry import load_calibrated_model, load_trained_model
from src.models.explainability import explain_patient, PatientShapExplanation


class TriageState(TypedDict, total=False):
    patient_id: str
    patient_row: Dict[str, Any]
    lab_history: List[Dict[str, Any]]
    medications: List[Dict[str, Any]]
    trend_report: Dict[str, Any]
    kfre_result: Dict[str, Any]
    feature_row: Dict[str, Any]
    selected_features: List[str]
    xgb_risk_prob: float
    risk_tier: str
    shap_explanation: Dict[str, Any]
    guardrail_eval: Dict[str, Any]
    errors: List[str]


class PatientTriageBundle(BaseModel):
    """Unified agentic output consumed by FastAPI HIL backend and React Nurse Dashboard."""
    patient_id: str
    risk_tier: str
    xgb_risk_prob: float
    trend_report: PatientTrendReport
    kfre_result: KFREResult
    selected_features: List[str]
    shap_explanation: PatientShapExplanation
    guardrail_evaluation: GuardrailEvaluation


def _node_validate_inputs(state: TriageState) -> TriageState:
    labs = state.get("lab_history", [])
    if not labs:
        raise ValueError(f"Patient {state.get('patient_id')} has no lab observations.")
    return {**state, "errors": []}


def _node_lab_trend_and_kfre(state: TriageState) -> TriageState:
    p = state["patient_row"]
    labs = state["lab_history"]
    pid = state["patient_id"]

    trend = assess_patient_trend(
        patient_id=pid,
        age=int(p["age"]),
        is_female=bool(p["is_female"]),
        lab_history=labs,
    )
    kfre = calculate_kfre_4var(
        age=int(p["age"]),
        is_female=bool(p["is_female"]),
        egfr=float(trend.latest_egfr),
        uacr=float(trend.latest_uacr if trend.latest_uacr is not None else 10.0),
    )
    return {
        **state,
        "trend_report": trend.model_dump(),
        "kfre_result": kfre.model_dump(),
    }


def _node_score_risk_and_shap(state: TriageState, model: Any = None) -> TriageState:
    p_series = pd.Series(state["patient_row"])
    labs_df = pd.DataFrame(state["lab_history"])
    if "day_offset" not in labs_df.columns:
        labs_df = labs_df.sort_values("measurement_date").reset_index(drop=True)
        dates = pd.to_datetime(labs_df["measurement_date"])
        labs_df["day_offset"] = (dates - dates.iloc[0]).dt.days
    if "visit_index" not in labs_df.columns:
        labs_df["visit_index"] = range(1, len(labs_df) + 1)

    meds_list = state.get("medications", [])
    meds_df = pd.DataFrame(meds_list) if meds_list else pd.DataFrame(
        columns=["patient_id", "medication_name", "category", "is_active", "prescribed_date"]
    )

    feat_dict = _extract_single_patient_features(
        p_row=p_series,
        p_labs=labs_df,
        p_meds=meds_df,
        holdout_last_visit=False,
    )
    if feat_dict is None:
        raise ValueError(f"Insufficient longitudinal visits (<2) for ML feature scoring on {state['patient_id']}.")

    # Dynamic agentic feature selection: prune zero-variance / unavailable lab flags if needed
    canonical_cols = get_feature_columns()
    selected = [c for c in canonical_cols if c in feat_dict and pd.notna(feat_dict[c])]

    if model is None:
        model = load_trained_model()
    cal_model = load_calibrated_model()

    feat_df = pd.DataFrame([feat_dict])
    shap_exp = explain_patient(
        model=model,
        patient_features=feat_df,
        feature_names=canonical_cols,
        patient_id=state["patient_id"],
        top_k=5,
    )
    prob = round(float(cal_model.predict_proba(feat_df[canonical_cols].astype(float))[0, 1]), 4)
    shap_exp.predicted_risk_prob = prob
    if prob >= 0.50:
        tier = "CRITICAL"
    elif prob >= 0.20:
        tier = "HIGH"
    elif prob >= 0.10:
        tier = "MODERATE"
    else:
        tier = "LOW"

    return {
        **state,
        "feature_row": feat_dict,
        "selected_features": selected,
        "xgb_risk_prob": prob,
        "risk_tier": tier,
        "shap_explanation": shap_exp.model_dump(),
    }


def _node_kdigo_rag_guardrails(state: TriageState) -> TriageState:
    trend = state["trend_report"]
    feat = state["feature_row"]
    slope = (
        trend["longitudinal_metrics"]["egfr_slope_annualized"]
        if trend.get("longitudinal_metrics")
        else 0.0
    )

    guardrail = evaluate_clinical_guardrails(
        patient_id=state["patient_id"],
        g_stage=trend["latest_g_stage"],
        a_stage=trend["latest_a_stage"],
        egfr_latest=float(trend["latest_egfr"]),
        egfr_slope=float(slope),
        uacr_latest=float(feat["uacr_latest"]),
        risk_prob=float(state["xgb_risk_prob"]),
        has_diabetes=bool(feat["has_diabetes"]),
        has_hypertension=bool(feat["has_hypertension"]),
        prior_aki=bool(feat["prior_aki"]),
        active_nsaid=bool(feat["active_nsaid"]),
        active_raas=bool(feat["active_raas"]),
        active_sglt2i=bool(feat["active_sglt2i"]),
        potassium_latest=float(feat.get("potassium_latest", 4.2)),
        systolic_bp_latest=int(feat.get("sbp_latest", 125)),
        hba1c_latest=float(feat.get("hba1c_latest", 5.8)),
        acute_scr_spike=bool(trend.get("acute_scr_spike", False)),
    )
    return {**state, "guardrail_eval": guardrail.model_dump()}


def run_agentic_triage(
    patient_id: str,
    patient_row: Dict[str, Any],
    lab_history: List[Dict[str, Any]],
    medications: Optional[List[Dict[str, Any]]] = None,
    model: Any = None,
) -> PatientTriageBundle:
    """Executes the multi-step LangGraph triage workflow for one patient."""
    initial_state: TriageState = {
        "patient_id": patient_id,
        "patient_row": patient_row,
        "lab_history": lab_history,
        "medications": medications or [],
    }

    try:
        from langgraph.graph import END, StateGraph

        graph = StateGraph(TriageState)
        graph.add_node("validate_inputs", _node_validate_inputs)
        graph.add_node("lab_trend_and_kfre", _node_lab_trend_and_kfre)
        graph.add_node("score_risk_and_shap", lambda st: _node_score_risk_and_shap(st, model=model))
        graph.add_node("kdigo_rag_guardrails", _node_kdigo_rag_guardrails)

        graph.set_entry_point("validate_inputs")
        graph.add_edge("validate_inputs", "lab_trend_and_kfre")
        graph.add_edge("lab_trend_and_kfre", "score_risk_and_shap")
        graph.add_edge("score_risk_and_shap", "kdigo_rag_guardrails")
        graph.add_edge("kdigo_rag_guardrails", END)

        app = graph.compile()
        final_state = app.invoke(initial_state)
    except ImportError:
        # Equivalent deterministic state-machine fallback if langgraph is unavailable
        st = _node_validate_inputs(initial_state)
        st = _node_lab_trend_and_kfre(st)
        st = _node_score_risk_and_shap(st, model=model)
        final_state = _node_kdigo_rag_guardrails(st)

    return PatientTriageBundle(
        patient_id=patient_id,
        risk_tier=final_state["risk_tier"],
        xgb_risk_prob=final_state["xgb_risk_prob"],
        trend_report=PatientTrendReport(**final_state["trend_report"]),
        kfre_result=KFREResult(**final_state["kfre_result"]),
        selected_features=final_state["selected_features"],
        shap_explanation=PatientShapExplanation(**final_state["shap_explanation"]),
        guardrail_evaluation=GuardrailEvaluation(**final_state["guardrail_eval"]),
    )
