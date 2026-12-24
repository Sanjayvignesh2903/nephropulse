"""Clinical analysis, RAG guardrail, and LangGraph orchestration agents."""

from src.agents.lab_trend_agent import (
    calculate_egfr_ckd_epi_2021,
    classify_kdigo_g_stage,
    classify_kdigo_a_stage,
    compute_longitudinal_slopes,
    assess_patient_trend,
    LabMeasurement,
    PatientTrendReport,
    ProgressionCategory,
)
from src.agents.clinical_guardrail_agent import (
    KDIGOGuidelineRAG,
    evaluate_clinical_guardrails,
    GuardrailEvaluation,
    ProposedClinicalAction,
    RetrievedGuidelineCitation,
)


def __getattr__(name: str):
    """Lazy-load orchestration agent to avoid circular imports with src.models."""
    if name in ("run_agentic_triage", "PatientTriageBundle"):
        from src.agents import feature_selection_agent
        return getattr(feature_selection_agent, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    "calculate_egfr_ckd_epi_2021",
    "classify_kdigo_g_stage",
    "classify_kdigo_a_stage",
    "compute_longitudinal_slopes",
    "assess_patient_trend",
    "LabMeasurement",
    "PatientTrendReport",
    "ProgressionCategory",
    "KDIGOGuidelineRAG",
    "evaluate_clinical_guardrails",
    "GuardrailEvaluation",
    "ProposedClinicalAction",
    "RetrievedGuidelineCitation",
    "run_agentic_triage",
    "PatientTriageBundle",
]
