"""Unit and clinical safety tests for KDIGO 2024 RAG and LangGraph Triage Agent."""

import pandas as pd
import pytest

from src.agents.clinical_guardrail_agent import (
    KDIGOGuidelineRAG,
    evaluate_clinical_guardrails,
)
from src.agents.feature_selection_agent import run_agentic_triage
from src.agents.lab_trend_agent import assess_patient_trend


class TestKDIGOGuidelineRAGAndGuardrails:
    """Validates RAG retrieval accuracy, drug-lab contraindications, and HIL invariants."""

    def test_rag_retrieves_nsaid_guideline_for_nsaid_query(self):
        rag = KDIGOGuidelineRAG()
        citations = rag.retrieve("active NSAID ibuprofen nephrotoxic declining eGFR", top_k=2)
        assert len(citations) == 2
        chunk_ids = [c.chunk_id for c in citations]
        assert "KDIGO-2024-§3.4" in chunk_ids

    def test_guardrails_block_auto_dispatch_and_require_hil(self):
        eval_res = evaluate_clinical_guardrails(
            patient_id="PT-TEST-001",
            g_stage="G2",
            a_stage="A2",
            egfr_latest=67.4,
            egfr_slope=-11.49,
            uacr_latest=51.7,
            risk_prob=0.95,
            has_diabetes=True,
            has_hypertension=True,
            prior_aki=False,
            active_nsaid=True,
            active_raas=False,
            active_sglt2i=False,
        )
        assert eval_res.auto_dispatch_blocked is True
        assert eval_res.guardrail_checks_passed is True
        assert len(eval_res.proposed_actions) >= 3
        for act in eval_res.proposed_actions:
            assert act.status == "PENDING_REVIEW"
            assert act.hil_approval_required is True

    def test_hyperkalemia_blocks_raas_recommendation(self):
        eval_res = evaluate_clinical_guardrails(
            patient_id="PT-HYPERK-002",
            g_stage="G3a",
            a_stage="A2",
            egfr_latest=52.0,
            egfr_slope=-4.0,
            uacr_latest=120.0,
            risk_prob=0.60,
            has_diabetes=False,
            has_hypertension=True,
            prior_aki=False,
            active_nsaid=False,
            active_raas=False,
            active_sglt2i=False,
            potassium_latest=5.6,
        )
        action_ids = [a.action_id for a in eval_res.proposed_actions]
        assert "ACT-PT-HYPERK-002-HYPERKALEMIA" in action_ids
        assert "ACT-PT-HYPERK-002-REVIEW-RAAS" not in action_ids

    def test_acute_creatinine_spike_flagged_as_aki_signal(self):
        report = assess_patient_trend(
            patient_id="PT-AKI-003",
            age=60,
            is_female=False,
            lab_history=[
                {"measurement_date": "2026-01-01", "serum_creatinine": 0.90, "uacr": 20.0},
                {"measurement_date": "2026-04-01", "serum_creatinine": 1.55, "uacr": 45.0},
            ],
        )
        assert report.acute_scr_spike is True


class TestLangGraphTriageWorkflow:
    """End-to-end test of LangGraph orchestration on real cohort patient NP-PT-00077."""

    def test_end_to_end_triage_for_silent_rapid_progressor(self):
        pts = pd.read_parquet("data/raw/patients.parquet")
        labs = pd.read_parquet("data/raw/longitudinal_labs.parquet")
        meds = pd.read_parquet("data/raw/claims_medications.parquet")

        pid = "NP-PT-00077"
        p_row = pts[pts["patient_id"] == pid].iloc[0].to_dict()
        p_labs = labs[labs["patient_id"] == pid].to_dict("records")
        p_meds = meds[meds["patient_id"] == pid].to_dict("records")

        bundle = run_agentic_triage(
            patient_id=pid,
            patient_row=p_row,
            lab_history=p_labs,
            medications=p_meds,
        )

        assert bundle.patient_id == pid
        assert bundle.risk_tier in ("CRITICAL", "HIGH")
        assert bundle.xgb_risk_prob >= 0.50
        assert bundle.trend_report.is_rapid_progressor is True
        assert len(bundle.selected_features) == 36
        assert len(bundle.shap_explanation.top_risk_drivers) > 0
        assert bundle.guardrail_evaluation.auto_dispatch_blocked is True
        assert all(a.status == "PENDING_REVIEW" for a in bundle.guardrail_evaluation.proposed_actions)
