"""KDIGO 2024 Clinical RAG & Deterministic Safety Guardrail Agent.

Provides:
1. Curated KDIGO 2024 Chronic Kidney Disease Guideline Knowledge Base.
2. Offline-safe TF-IDF RAG retriever returning source-cited clinical evidence
   grounded to the patient's exact G-stage, A-stage, slope, labs, and medications.
3. Deterministic clinical safety guardrails enforcing strict Human-in-the-Loop
   (HIL) nurse sign-off before any action can be dispatched—including drug-lab
   contraindication checks (Hyperkalemia + RAAS blockade, NSAIDs, Acute Scr spikes).
"""

from __future__ import annotations

from typing import Dict, List, Optional
import numpy as np
from pydantic import BaseModel, Field
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


KDIGO_GUIDELINE_CHUNKS: List[Dict[str, str]] = [
    {
        "chunk_id": "KDIGO-2024-§1.3",
        "title": "Rapid CKD Progression Definition (> 5 mL/min/1.73m²/yr)",
        "text": (
            "Sustained decline in eGFR exceeding 5 mL/min/1.73m2 per year defines rapid progression "
            "even in early stage G1 or G2 patients with eGFR >= 60. Requires urgent investigation of "
            "reversible causes (nephrotoxins, volume depletion, obstruction), repeat creatinine/UACR "
            "within 30 to 90 days, and early nephrology consultation."
        ),
        "recommended_order": "Order repeat BMP/Creatinine & UACR within 30-90 days; evaluate for nephrology referral.",
    },
    {
        "chunk_id": "KDIGO-2024-§3.2",
        "title": "Blood Pressure & Glycemic Targets in CKD",
        "text": (
            "Adults with high BP and CKD should target systolic BP < 120-130 mmHg when tolerated. "
            "For diabetic kidney disease, optimize glycemic control (target HbA1c < 7.0-7.5%) alongside "
            "cardiorenal-protective therapy to reduce microvascular glomerular injury."
        ),
        "recommended_order": "Review antihypertensive and diabetes regimen to bring SBP < 130 mmHg and HbA1c < 7.5%.",
    },
    {
        "chunk_id": "KDIGO-2024-§3.4",
        "title": "Nephrotoxic Medication Avoidance (NSAIDs)",
        "text": (
            "Avoid chronic or high-dose NSAID (Ibuprofen, Naproxen, Meloxicam) exposure in patients "
            "with CKD, rising creatinine, albuminuria, or rapid eGFR decline. NSAIDs constrict the "
            "afferent arteriole and accelerate acute-on-chronic kidney injury, especially without RAAS protection."
        ),
        "recommended_order": "Flag active NSAID for clinician medication reconciliation and safer analgesic substitution.",
    },
    {
        "chunk_id": "KDIGO-2024-§3.5",
        "title": "RAAS Blockade (ACEi / ARB) for Albuminuria & Hypertension",
        "text": (
            "Treat patients with CKD, hypertension, and moderate-to-severe albuminuria (A2: 30-300 mg/g "
            "or A3: >300 mg/g) using an ACE inhibitor or ARB titrated to maximum tolerated dose, provided "
            "serum potassium remains < 5.2 mEq/L."
        ),
        "recommended_order": "Review antihypertensive regimen for ACEi/ARB initiation or titration; target BP < 130/80 mmHg.",
    },
    {
        "chunk_id": "KDIGO-2024-§3.6",
        "title": "SGLT2 Inhibitor Initiation & Cardiorenal Protection",
        "text": (
            "Initiate SGLT2 inhibitors (Empagliflozin, Dapagliflozin) in adults with CKD and type 2 diabetes "
            "or albuminuria (UACR >= 30 mg/g, stage A2/A3) and eGFR >= 20 to slow progression and reduce "
            "cardiovascular and kidney failure risk."
        ),
        "recommended_order": "Evaluate eligibility for SGLT2 inhibitor initiation to slow eGFR decline.",
    },
    {
        "chunk_id": "KDIGO-2024-§3.7",
        "title": "Hyperkalemia & Acute Kidney Injury (AKI) Safety Guardrail",
        "text": (
            "Serum potassium >= 5.2 mEq/L is a contraindication to starting or escalating ACEi/ARB therapy "
            "and requires urgent repeat electrolytes and medication review. An acute serum creatinine jump "
            ">= 0.3 mg/dL or >= 1.5x prior baseline signals suspected Acute Kidney Injury (AKI)."
        ),
        "recommended_order": "Hold RAAS escalation; order urgent repeat BMP (Potassium/Creatinine) & volume assessment.",
    },
    {
        "chunk_id": "KDIGO-2024-§4.1",
        "title": "Prior AKI Recovery & Post-AKI Surveillance",
        "text": (
            "Patients with a prior Acute Kidney Injury (AKI) episode face doubled risk of progressive CKD "
            "and require structured longitudinal eGFR and UACR surveillance every 3 to 6 months to detect "
            "delayed maladaptive nephron loss."
        ),
        "recommended_order": "Enroll patient in post-AKI longitudinal renal surveillance (every 3 months).",
    },
    {
        "chunk_id": "KDIGO-2024-§5.1",
        "title": "Late-Stage G4/G5 & Severe Albuminuria A3 Referral",
        "text": (
            "Refer patients with eGFR < 30 mL/min/1.73m2 (stage G4 or G5), persistent UACR > 300 mg/g (A3), "
            "or 5-year KFRE risk > 3-5% to specialist nephrology care for complication management and "
            "kidney replacement therapy planning."
        ),
        "recommended_order": "Place urgent Specialist Nephrology Referral and review anemia/potassium/bone labs.",
    },
]


class RetrievedGuidelineCitation(BaseModel):
    """Single KDIGO guideline chunk retrieved via RAG."""
    chunk_id: str
    title: str
    similarity_score: float = Field(..., ge=0.0, le=1.0)
    excerpt: str
    recommended_order: str


class ProposedClinicalAction(BaseModel):
    """Structured nurse-reviewable action gated by strict HIL policy."""
    action_id: str
    priority: str = Field(..., description="CRITICAL, HIGH, MODERATE, ROUTINE")
    action_title: str
    rationale: str
    kdigo_citation: str
    status: str = Field("PENDING_REVIEW", description="Always starts PENDING_REVIEW; never auto-executed")
    hil_approval_required: bool = True


class GuardrailEvaluation(BaseModel):
    """Complete RAG + safety guardrail output attached to a patient alert."""
    patient_id: str
    clinical_summary: str
    citations: List[RetrievedGuidelineCitation]
    proposed_actions: List[ProposedClinicalAction]
    auto_dispatch_blocked: bool = True
    guardrail_checks_passed: bool = True


class KDIGOGuidelineRAG:
    """TF-IDF Vector Retriever over KDIGO 2024 CKD clinical guideline chunks."""

    def __init__(self, chunks: Optional[List[Dict[str, str]]] = None):
        self.chunks = chunks or KDIGO_GUIDELINE_CHUNKS
        corpus = [f"{c['title']} {c['text']} {c['recommended_order']}" for c in self.chunks]
        self.vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
        self.matrix = self.vectorizer.fit_transform(corpus)

    def retrieve(self, clinical_query: str, top_k: int = 3) -> List[RetrievedGuidelineCitation]:
        """Retrieves top_k relevant KDIGO guideline sections for a patient context query."""
        q_vec = self.vectorizer.transform([clinical_query])
        sims = cosine_similarity(q_vec, self.matrix).ravel()
        top_indices = np.argsort(sims)[::-1][:top_k]

        results: List[RetrievedGuidelineCitation] = []
        for idx in top_indices:
            chunk = self.chunks[int(idx)]
            results.append(
                RetrievedGuidelineCitation(
                    chunk_id=chunk["chunk_id"],
                    title=chunk["title"],
                    similarity_score=round(float(sims[int(idx)]), 4),
                    excerpt=chunk["text"],
                    recommended_order=chunk["recommended_order"],
                )
            )
        return results


_DEFAULT_RAG = KDIGOGuidelineRAG()


def evaluate_clinical_guardrails(
    patient_id: str,
    g_stage: str,
    a_stage: str,
    egfr_latest: float,
    egfr_slope: float,
    uacr_latest: float,
    risk_prob: float,
    has_diabetes: bool,
    has_hypertension: bool,
    prior_aki: bool,
    active_nsaid: bool,
    active_raas: bool,
    active_sglt2i: bool,
    potassium_latest: float = 4.2,
    systolic_bp_latest: int = 125,
    hba1c_latest: float = 5.8,
    acute_scr_spike: bool = False,
) -> GuardrailEvaluation:
    """Runs RAG guideline retrieval + deterministic clinical & drug-lab safety guardrails.

    Guarantees:
    - Never modifies numerical eGFR, slopes, or ML probabilities.
    - Checks contraindications (e.g., Hyperkalemia K+ >= 5.2 blocks RAAS recommendation).
    - Every proposed clinical action starts with status='PENDING_REVIEW' and
      hil_approval_required=True.
    """
    query_parts = [
        f"CKD stage {g_stage} albuminuria {a_stage}",
        f"eGFR {egfr_latest:.1f} UACR {uacr_latest:.1f}",
    ]
    if egfr_slope < -5.0:
        query_parts.append("rapid progression sustained decline eGFR > 5 mL/min/1.73m2 per year")
    if acute_scr_spike or potassium_latest >= 5.2:
        query_parts.append("hyperkalemia potassium acute kidney injury AKI creatinine jump contraindication")
    if active_nsaid:
        query_parts.append("NSAID nephrotoxic ibuprofen naproxen avoidance")
    if has_diabetes or a_stage in ("A2", "A3"):
        query_parts.append("SGLT2 inhibitor empagliflozin dapagliflozin albuminuria diabetes")
    if has_hypertension or a_stage in ("A2", "A3"):
        query_parts.append("RAAS ACE inhibitor ARB hypertension albuminuria blood pressure")
    if systolic_bp_latest >= 140 or hba1c_latest >= 8.0:
        query_parts.append("high blood pressure systolic hypertension HbA1c glycemic control")
    if prior_aki:
        query_parts.append("prior Acute Kidney Injury AKI surveillance")
    if g_stage in ("G4", "G5") or a_stage == "A3":
        query_parts.append("nephrology referral G4 G5 severe albuminuria A3")

    citations = _DEFAULT_RAG.retrieve(" ".join(query_parts), top_k=3)

    actions: List[ProposedClinicalAction] = []

    # 1. Acute Kidney Injury (AKI) Spike Guard
    if acute_scr_spike:
        actions.append(
            ProposedClinicalAction(
                action_id=f"ACT-{patient_id}-AKI-SPIKE",
                priority="CRITICAL",
                action_title="Urgent AKI Workup: Acute Creatinine Spike Detected",
                rationale="Latest serum creatinine jumped >= 0.3 mg/dL or >= 1.5x prior value; rule out dehydration, obstruction, or nephrotoxin.",
                kdigo_citation="KDIGO-2024-§3.7",
                status="PENDING_REVIEW",
                hil_approval_required=True,
            )
        )

    # 2. Hyperkalemia Safety Contraindication Guard
    hyperkalemia = potassium_latest >= 5.2
    if hyperkalemia:
        actions.append(
            ProposedClinicalAction(
                action_id=f"ACT-{patient_id}-HYPERKALEMIA",
                priority="CRITICAL" if active_raas else "HIGH",
                action_title="Hyperkalemia Safety Alert (K+ >= 5.2 mEq/L): Hold RAAS & Repeat BMP",
                rationale=f"Potassium is elevated ({potassium_latest:.1f} mEq/L); ACEi/ARB initiation or escalation is contraindicated.",
                kdigo_citation="KDIGO-2024-§3.7",
                status="PENDING_REVIEW",
                hil_approval_required=True,
            )
        )

    # 3. Rapid Progression / High Calibrated Risk
    if egfr_slope < -5.0 or risk_prob >= 0.20:
        actions.append(
            ProposedClinicalAction(
                action_id=f"ACT-{patient_id}-RAPID-PANEL",
                priority="CRITICAL" if egfr_slope < -5.0 else "HIGH",
                action_title="Order Repeat Renal Panel (BMP + UACR) in 30–90 Days",
                rationale=(
                    f"Annualized eGFR slope is {egfr_slope:.2f} mL/min/1.73m²/yr "
                    f"(calibrated ML rapid-progression risk {risk_prob*100:.1f}%)."
                ),
                kdigo_citation="KDIGO-2024-§1.3",
                status="PENDING_REVIEW",
                hil_approval_required=True,
            )
        )

    # 4. Nephrotoxic NSAID Alert
    if active_nsaid:
        actions.append(
            ProposedClinicalAction(
                action_id=f"ACT-{patient_id}-STOP-NSAID",
                priority="CRITICAL",
                action_title="Nephrotoxic Medication Alert: Review & Discontinue Active NSAID",
                rationale="Active NSAID prescription detected alongside declining renal trajectory.",
                kdigo_citation="KDIGO-2024-§3.4",
                status="PENDING_REVIEW",
                hil_approval_required=True,
            )
        )

    # 5. SGLT2i Protection Eligibility
    if (has_diabetes or a_stage in ("A2", "A3")) and not active_sglt2i and egfr_latest >= 20.0:
        actions.append(
            ProposedClinicalAction(
                action_id=f"ACT-{patient_id}-START-SGLT2I",
                priority="HIGH",
                action_title="Consider Cardiorenal-Protective SGLT2 Inhibitor Initiation",
                rationale=f"Diabetes/albuminuria ({a_stage}) with eGFR {egfr_latest:.1f} >= 20 and no active SGLT2i.",
                kdigo_citation="KDIGO-2024-§3.6",
                status="PENDING_REVIEW",
                hil_approval_required=True,
            )
        )

    # 6. RAAS Blockade Eligibility (Safely gated: BLOCKED if hyperkalemia or AKI spike!)
    if (has_hypertension or a_stage in ("A2", "A3")) and not active_raas and not hyperkalemia and not acute_scr_spike:
        actions.append(
            ProposedClinicalAction(
                action_id=f"ACT-{patient_id}-REVIEW-RAAS",
                priority="MODERATE",
                action_title="Review ACEi / ARB (RAAS Blockade) Eligibility",
                rationale=f"Hypertension or albuminuria ({a_stage}) with normal K+ ({potassium_latest:.1f} mEq/L) and no active RAAS.",
                kdigo_citation="KDIGO-2024-§3.5",
                status="PENDING_REVIEW",
                hil_approval_required=True,
            )
        )

    # 7. Uncontrolled BP / Diabetes Control
    if systolic_bp_latest >= 140 or (has_diabetes and hba1c_latest >= 8.0):
        reasons = []
        if systolic_bp_latest >= 140:
            reasons.append(f"SBP {systolic_bp_latest} mmHg >= 140")
        if has_diabetes and hba1c_latest >= 8.0:
            reasons.append(f"HbA1c {hba1c_latest:.1f}% >= 8.0%")
        actions.append(
            ProposedClinicalAction(
                action_id=f"ACT-{patient_id}-METABOLIC-BP",
                priority="MODERATE",
                action_title="Optimize Blood Pressure & Glycemic Targets",
                rationale=f"Modifiable progression accelerators detected: {', '.join(reasons)}.",
                kdigo_citation="KDIGO-2024-§3.2",
                status="PENDING_REVIEW",
                hil_approval_required=True,
            )
        )

    # 8. Late-Stage / Macroalbuminuria Nephrology Referral
    if g_stage in ("G4", "G5") or a_stage == "A3":
        actions.append(
            ProposedClinicalAction(
                action_id=f"ACT-{patient_id}-NEPH-REFERRAL",
                priority="CRITICAL",
                action_title="Initiate Urgent Specialist Nephrology Referral",
                rationale=f"Patient reached advanced KDIGO stage {g_stage}/{a_stage}.",
                kdigo_citation="KDIGO-2024-§5.1",
                status="PENDING_REVIEW",
                hil_approval_required=True,
            )
        )

    if not actions:
        actions.append(
            ProposedClinicalAction(
                action_id=f"ACT-{patient_id}-ROUTINE",
                priority="ROUTINE",
                action_title="Continue Routine Annual CKD Screening",
                rationale=f"Stable trajectory (slope {egfr_slope:+.2f} mL/min/yr, ML risk {risk_prob*100:.1f}%).",
                kdigo_citation=citations[0].chunk_id if citations else "KDIGO-2024-§1.3",
                status="PENDING_REVIEW",
                hil_approval_required=True,
            )
        )

    top_cite = citations[0].chunk_id if citations else "KDIGO-2024-§1.3"
    summary = (
        f"Patient {patient_id} ({g_stage}/{a_stage}, eGFR {egfr_latest:.1f}, slope {egfr_slope:+.2f}/yr, "
        f"ML risk {risk_prob*100:.1f}%): {len(actions)} KDIGO-grounded action(s) queued for Nurse HIL approval "
        f"(primary citation: {top_cite})."
    )

    return GuardrailEvaluation(
        patient_id=patient_id,
        clinical_summary=summary,
        citations=citations,
        proposed_actions=actions,
        auto_dispatch_blocked=True,
        guardrail_checks_passed=all(a.hil_approval_required and a.status == "PENDING_REVIEW" for a in actions),
    )
