"""Builds a comprehensive, multi-page Technical & Presenter PDF Guide for Week 2."""

from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

NAVY = colors.HexColor("#0B1E33")
TEAL = colors.HexColor("#008075")
SLATE = colors.HexColor("#334155")
ICE = colors.HexColor("#F0F5F8")
BORDER = colors.HexColor("#CBD5E1")
CODE_BG = colors.HexColor("#E2E8F0")


def build_pdf():
    out_pdf = Path("docs/presentation/NephroPulse_Week2_Detailed_Guide.pdf")
    out_pdf.parent.mkdir(parents=True, exist_ok=True)

    doc = SimpleDocTemplate(
        str(out_pdf),
        pagesize=letter,
        leftMargin=0.55 * inch,
        rightMargin=0.55 * inch,
        topMargin=0.5 * inch,
        bottomMargin=0.5 * inch,
    )

    styles = getSampleStyleSheet()
    s_title = ParagraphStyle("DTitle", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=17.5, textColor=NAVY, alignment=0, spaceAfter=3)
    s_sub = ParagraphStyle("DSub", parent=styles["Normal"], fontName="Helvetica", fontSize=9, textColor=TEAL, spaceAfter=8)
    s_h1 = ParagraphStyle("DH1", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=12, textColor=NAVY, spaceBefore=10, spaceAfter=4)
    s_h2 = ParagraphStyle("DH2", parent=styles["Heading3"], fontName="Helvetica-Bold", fontSize=10, textColor=TEAL, spaceBefore=6, spaceAfter=2)
    s_body = ParagraphStyle("DBody", parent=styles["Normal"], fontName="Helvetica", fontSize=9.2, leading=13, textColor=SLATE, spaceAfter=4)
    s_box = ParagraphStyle("DBox", parent=styles["Normal"], fontName="Helvetica", fontSize=9.0, leading=12.8, textColor=NAVY, leftIndent=8, rightIndent=8, backColor=ICE, borderPadding=6, spaceAfter=5)
    s_code = ParagraphStyle("DCode", parent=styles["Code"], fontName="Courier", fontSize=7.8, leading=10.8, textColor=NAVY, backColor=CODE_BG, leftIndent=8, rightIndent=8, borderPadding=5, spaceAfter=4)
    s_th = ParagraphStyle("DTH", fontName="Helvetica-Bold", fontSize=8.8, textColor=colors.white)

    story = []
    story.append(Paragraph("NephroPulse (PredictMed) — Detailed Technical &amp; Presenter Guide", s_title))
    story.append(Paragraph("Team 6: Fuego X  |  Virtusa Jatayu Stage 2 (Weeks 1–2 Complete)  |  Dec 11, 2026  |  Mentor: Padmavathi Venugopal", s_sub))
    story.append(HRFlowable(width="100%", thickness=1.5, color=TEAL, spaceAfter=6))

    # 1. Problem & Clinical Differentiation
    story.append(Paragraph("1. Clinical Problem &amp; Why NephroPulse Is Different", s_h1))
    story.append(Paragraph("• <b>Standard EHR (Electronic Health Record) Alerts:</b> Fire only when eGFR drops below <b>60 mL/min/1.73m²</b> (Stage 3–5), after ~50% kidney function is already lost.", s_body))
    story.append(Paragraph("• <b>4-Variable KFRE (Kidney Failure Risk Equation):</b> Tangri et al. baseline uses only 4 static numbers (<b>Age, Sex, latest eGFR, latest UACR</b>) from a single visit—built for late Stage 3–5 failure, missing early velocity and medications.", s_body))
    story.append(Paragraph("• <b>NephroPulse Approach:</b> Detects <b>Stage 1–2 Silent Rapid Progressors</b> losing <b>&gt; 5.0 mL/min/1.73m²/year</b> (KDIGO 2024) using longitudinal slopes, explains drivers with <b>TreeSHAP</b>, cites <b>KDIGO RAG</b> guidelines, and enforces <b>Nurse HIL (Human-in-the-Loop)</b> approval.", s_body))

    # 2. Data Cleaning & Longitudinal Generation
    story.append(Paragraph("2. How the Dataset Was Audited, Cleaned &amp; Built", s_h1))
    story.append(Paragraph("A. Raw Kaggle Seed Audit &amp; Clinical Restoration (src/ingestion/clean_kaggle_seed.py)", s_h2))
    story.append(Spacer(1, 3))
    story.append(Paragraph(
        "• <b>Raw Input:</b> <i>Testing_CKD_dataset.csv</i> (<b>4,800 patients, 36 clinical features</b>).<br/>"
        "• <b>Critical Bug Discovered:</b> All <b>3,615 Healthy Kidney rows had Serum Creatinine = 0.0 mg/dL</b> (biologically impossible; normal adult range is 0.6–1.3 mg/dL) and CKD rows used coarse integers (1, 2, 4, 7).<br/>"
        "• <b>Clinical Repair:</b> We mathematically inverted the race-free <b>CKD-EPI 2021</b> equation against each patient's recorded eGFR, Age, and Sex to restore continuous physiological creatinine (<b>0.71 mg/dL</b> healthy mean; 1.06 mild; 1.71 moderate; 2.93 severe; 6.00 Stage 5), recalculated eGFR forward, and assigned KDIGO G1–G5 &amp; A1–A3 stages.<br/>"
        "• <b>Clean Seed Output:</b> <i>data/seeds/kaggle_ckd_cleaned.parquet</i> (4,800 rows × 42 standardized columns).",
        s_box
    ))

    story.append(Paragraph("B. Multi-Year Longitudinal Cohort Generation (src/ingestion/synthetic_generator.py)", s_h2))
    story.append(Spacer(1, 3))
    story.append(Paragraph(
        "• <b>Why Generated:</b> Static Kaggle rows have zero visit dates, making slope regression and streaming impossible. We sampled <b>1,000 real baselines</b> from the cleaned Kaggle seed and simulated <b>3 to 6 outpatient visits over 2 years (730 days)</b>.<br/>"
        "• <b>3 Realistic Phenotypes:</b> <b>612 Stable</b> (-1.0 to +0.2/yr), <b>245 Moderate Progressors</b> (-4.5 to -2.0/yr), and <b>143 Rapid Progressors</b> (-14.0 to -5.5/yr, with <b>121 starting in early Stage G1/G2</b>).<br/>"
        "• <b>Final Normalized Tables:</b> <b>1,000 patients</b> (<i>patients.parquet</i>), <b>4,471 longitudinal lab visits</b> with BP, HbA1c, BUN, Hemoglobin, K+, Na+ (<i>longitudinal_labs.parquet</i>), and <b>770 pharmacy claims</b> covering nephrotoxic <b>NSAIDs (191)</b>, <b>RAAS/ACEi (373)</b>, and <b>SGLT2i (206)</b>.",
        s_box
    ))

    # 3. Feature Engineering & Leakage Prevention
    story.append(Paragraph("3. How the 36 Features Were Engineered With Zero Data Leakage (feature_pipeline.py)", s_h1))
    story.append(Paragraph("• <b>Temporal Holdout (holdout_last_visit=True):</b> For every patient (3–6 visits), all <b>36 ML features are computed strictly from pre-outcome visits 1 .. (N-1)</b>. The final visit is held out so future labs never leak into training inputs.", s_body))
    story.append(Paragraph("• <b>Oracle Exclusion:</b> Simulation ground-truth columns (<i>target_annual_slope, phenotype_ground_truth, baseline_egfr, baseline_scr, baseline_uacr</i>) are strictly excluded from <i>FEATURE_COLUMNS</i> and enforced by unit tests.", s_body))
    story.append(Paragraph("• <b>Feature Groups (36 Total):</b> Demographics &amp; comorbidities (6: age, sex, BMI, diabetes, hypertension, prior AKI) + eGFR/Creatinine velocity via <b>Theil-Sen robust slope &amp; volatility</b> (8) + UACR growth/slope (4) + Vitals &amp; metabolic labs (10: SBP, DBP, HbA1c, BUN, Hb, K+, Na+) + Visit density (2) + Medication exposure &amp; 4-var KFRE probs (6).", s_body))

    # 4. XGBoost Training & Benchmark
    story.append(Paragraph("4. How XGBoost Was Trained, Cross-Validated &amp; Benchmarked (xgboost_risk.py)", s_h1))
    story.append(Paragraph(
        "• <b>Train/Test Split:</b> Stratified 80/20 split (<b>800 train / 200 holdout test</b>, 14.3% rapid-progressor prevalence, <i>random_state=42</i>).<br/>"
        "• <b>Class Imbalance Handling:</b> Applied <i>scale_pos_weight = n_neg / n_pos (~6.02)</i> to weight minority rapid progressors.<br/>"
        "• <b>Regularized Hyperparameters (config/model_config.yaml):</b> <i>n_estimators=180, max_depth=4, learning_rate=0.05, subsample=0.85, colsample_bytree=0.85, min_child_weight=3, reg_alpha=0.5, reg_lambda=1.5, eval_metric='aucpr'</i>. Screening cutoff = <b>0.35</b> to prioritize Stage 1–2 sensitivity.<br/>"
        "• <b>5-Fold Stratified CV (Train Set):</b> <b>ROC-AUC = 0.9486 ± 0.0386</b> | <b>PR-AUC = 0.8619 ± 0.0776</b>.<br/>"
        "• <b>MLflow Tracking (registry.py):</b> Logged all runs, parameters, lifts, and saved model artifacts to <i>sqlite:///mlflow.db</i>.",
        s_box
    ))

    bench_tbl = Table([
        [Paragraph("Metric (200-Pt Holdout)", s_th), Paragraph("4-Var KFRE (≥3% 5-yr)", s_th), Paragraph("NephroPulse XGBoost (≥0.35)", s_th), Paragraph("Lift", s_th)],
        [Paragraph("ROC-AUC", s_body), Paragraph("0.7193", s_body), Paragraph("<b>0.9605</b>", s_body), Paragraph("+0.2412", s_body)],
        [Paragraph("PR-AUC (Average Precision)", s_body), Paragraph("0.2445", s_body), Paragraph("<b>0.8150</b>", s_body), Paragraph("+0.5705", s_body)],
        [Paragraph("Brier Score (lower = better)", s_body), Paragraph("0.1784", s_body), Paragraph("<b>0.0589</b>", s_body), Paragraph("-0.1195", s_body)],
        [Paragraph("Overall Recall / Precision / F1", s_body), Paragraph("20.7% / 19.4% / 0.200", s_body), Paragraph("<b>79.3% / 63.9% / 0.708</b>", s_body), Paragraph("+58.6% Recall", s_body)],
        [Paragraph("<b>Early Stage (G1/G2) Recall</b>", s_body), Paragraph("<b>0.0% (0.0000)</b>", s_body), Paragraph("<b>81.8% (0.8182)</b>", s_body), Paragraph("<b>+81.8 pts</b>", s_body)],
    ], colWidths=[2.3 * inch, 1.75 * inch, 2.05 * inch, 1.3 * inch])
    bench_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, ICE]),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(bench_tbl)
    story.append(Spacer(1, 6))

    # 5. TreeSHAP & Fairness
    story.append(Paragraph("5. TreeSHAP Explainability &amp; Subgroup Fairness Audit (explainability.py)", s_h1))
    story.append(Paragraph("• <b>Top Global SHAP Risk Drivers (mean |SHAP|):</b> <i>uacr_ratio_latest_to_first</i> (0.945), <i>egfr_slope_annualized</i> (0.904), <i>egfr_volatility_std</i> (0.760), <i>observation_days</i> (0.664), <i>egfr_total_change</i> (0.516), <i>egfr_latest</i> (0.394), and <i>active_nsaid</i> (0.370).", s_body))
    story.append(Paragraph("• <b>Local Patient Proof (NP-PT-00077, 53F):</b> Her eGFR drops 89.4 → 67.4 (above the 60 EHR cutoff). Using only visits 1–3, XGBoost predicts <b>99.7% risk</b> driven by eGFR slope -10.61 (+1.812 SHAP), volatility 5.42 (+1.083 SHAP), and total drop -12.95 (+0.633 SHAP), with active SGLT2i (-0.092) as protective.", s_body))
    story.append(Paragraph("• <b>Fairness Audit Finding (Threshold 0.35):</b> Female ROC-AUC = <b>0.989</b> (TPR 1.000) vs. Male ROC-AUC = <b>0.951</b> (TPR 0.647, gap 0.353). Age TPRs: &lt;50 (0.786), 50–65 (0.714), &gt;65 (0.875). Because Male ROC-AUC is 0.951, ranking is strong—Week 3 adds probability calibration &amp; subgroup threshold tuning.", s_body))

    # 6. Live Demo Commands & Roadmap
    story.append(Paragraph("6. Live Demo Commands &amp; Weeks 3–4 Plan (43 / 43 Pytest Tests Passing)", s_h1))
    story.append(Paragraph("python -m mlflow ui --backend-store-uri sqlite:///mlflow.db --port 5000", s_code))
    story.append(Paragraph("python -m pytest tests/unit -v   # 43 / 43 passing (30 lab trend + 3 generator + 7 KFRE/features + 3 XGBoost/SHAP)", s_code))
    story.append(Paragraph("python -c \"import pandas as pd; from src.models.registry import load_trained_model; from src.models.feature_pipeline import get_feature_columns; from src.models.explainability import explain_patient; df = pd.read_parquet('data/processed/patient_features.parquet'); p = df[df['patient_id']=='NP-PT-00077']; m = load_trained_model(); print(explain_patient(m, p, get_feature_columns(), 'NP-PT-00077', top_k=3).model_dump_json(indent=2))\"", s_code))
    story.append(Paragraph("• <b>Week 3 (Dec 18):</b> Probability calibration + LangGraph feature/triage loop + KDIGO 2024 RAG citations + Kafka/PostgreSQL stream + FastAPI HIL APIs.<br/>• <b>Week 4 (Dec 24–31):</b> React/TS Nurse Approval Workbench (Worklist, slope charts, SHAP panel, Approve/Modify/Reject + audit log) + TMP-AD-AD-5-002 Architecture Doc &amp; Final Pitch.", s_box))

    doc.build(story)
    print(f"[SUCCESS] Generated Detailed Week 2 PDF Guide: {out_pdf}")


if __name__ == "__main__":
    build_pdf()
