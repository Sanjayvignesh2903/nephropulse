"""Builds a clean, 2-page print/screen-ready PDF Speaker Guide for Week 2 Mentor Connect."""

from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Table, TableStyle

NAVY = colors.HexColor("#0B1E33")
TEAL = colors.HexColor("#008075")
SLATE = colors.HexColor("#334155")
ICE = colors.HexColor("#F0F5F8")
BORDER = colors.HexColor("#CBD5E1")


def build_pdf():
    out_pdf = Path("docs/presentation/NephroPulse_Week2_Speaker_Guide.pdf")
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
    s_title = ParagraphStyle("W2Title", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=17, textColor=NAVY, alignment=0, spaceAfter=4)
    s_sub = ParagraphStyle("W2Sub", parent=styles["Normal"], fontName="Helvetica", fontSize=9, textColor=TEAL, spaceAfter=8)
    s_h1 = ParagraphStyle("W2H1", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=11.5, textColor=NAVY, spaceBefore=8, spaceAfter=4)
    s_h2 = ParagraphStyle("W2H2", parent=styles["Heading3"], fontName="Helvetica-Bold", fontSize=9.8, textColor=TEAL, spaceBefore=5, spaceAfter=2)
    s_body = ParagraphStyle("W2Body", parent=styles["Normal"], fontName="Helvetica", fontSize=8.8, leading=12.5, textColor=SLATE, spaceAfter=3)
    s_quote = ParagraphStyle("W2Quote", parent=styles["Normal"], fontName="Helvetica", fontSize=8.8, leading=12.5, textColor=NAVY, leftIndent=8, rightIndent=8, backColor=ICE, borderPadding=5, spaceAfter=4)
    s_code = ParagraphStyle("W2Code", parent=styles["Code"], fontName="Courier", fontSize=7.6, leading=10.5, textColor=NAVY, backColor=colors.HexColor("#E2E8F0"), leftIndent=8, rightIndent=8, borderPadding=4, spaceAfter=4)

    story = []
    story.append(Paragraph("NephroPulse (PredictMed) — Week 2 Speaker &amp; Roadmap Guide", s_title))
    story.append(Paragraph("Team 6: Fuego X  |  Virtusa Jatayu Stage 2  |  Dec 11, 2026 · 3:00–4:00 PM IST  |  Mentor: Padmavathi Venugopal", s_sub))
    story.append(HRFlowable(width="100%", thickness=1.5, color=TEAL, spaceAfter=6))

    story.append(Paragraph("1. Word-for-Word Script (6-Slide Deck + Live Demo)", s_h1))

    sections = [
        ("SLIDE 1 — Title (0:00 – 0:25)",
         "\"Good afternoon Padmavathi ma'am and everyone. We are <b>Team 6 — Fuego X</b>, presenting our <b>Week 2 progress on NephroPulse</b> for <b>PredictMed (Use Case 2)</b>. This week we completed our <b>4-variable KFRE (Kidney Failure Risk Equation)</b> baseline, engineered <b>36 leak-free longitudinal features</b>, trained our <b>XGBoost</b> model tracked in <b>MLflow</b>, and added <b>TreeSHAP</b> explainability and a <b>fairness audit</b>.\""),
        ("SLIDE 2 — What We Built Till Now (0:25 – 1:30)",
         "\"Across Weeks 1 and 2 we have four working layers: (1) <b>Clinical Ground Truth</b> using race-free CKD-EPI 2021, KDIGO 2024 staging, and Theil-Sen slope detection (&gt; 5 mL/min/yr). (2) <b>Audited Cohort</b> of 1,000 patients, 4,471 visits, and 770 Rx claims after fixing Kaggle's 0.0 creatinine bug. (3) <b>36 Leak-Free Features</b> built strictly from pre-outcome visits 1..(N-1) alongside Tangri's 4-var KFRE. (4) <b>XGBoost + 5-fold CV</b> logged in SQLite MLflow with TreeSHAP and Sex/Age fairness checks.\""),
        ("SLIDE 3 — Benchmark Result: XGBoost vs. 4-Var KFRE (1:30 – 2:45)",
         "\"On the exact same 200-patient holdout split: Static <b>4-var KFRE</b> achieved <b>0.719 ROC-AUC</b>, <b>0.244 PR-AUC</b>, and <b>0.0% recall</b> on Stage 1–2 rapid progressors. <b>NephroPulse XGBoost</b> achieved <b>0.961 ROC-AUC</b>, <b>0.815 PR-AUC</b>, cut Brier error from 0.178 to <b>0.059</b>, and caught <b>81.8% of Stage 1–2 rapid progressors</b> (+81.8 pts lift), with 5-fold CV ROC-AUC of <b>0.949 ± 0.039</b>.\""),
        ("SLIDE 4 — TreeSHAP &amp; Fairness Audit (2:45 – 4:00)",
         "\"Top global TreeSHAP drivers match clinical nephrology: <b>UACR growth ratio</b>, <b>eGFR annualized slope</b>, <b>eGFR volatility</b>, and <b>active NSAIDs</b>. In our fairness audit at threshold 0.35, <b>Male ROC-AUC is strong at 0.951</b> (vs. Female 0.989), but Male recall is <b>0.647</b> vs. Female <b>1.000</b> (gap 0.353). In Week 3 we will apply probability calibration and threshold tuning to close that gap.\""),
    ]
    for hdr, txt in sections:
        story.append(Paragraph(hdr, s_h2))
        story.append(Paragraph(txt, s_quote))

    story.append(Paragraph("SLIDE 5 &amp; LIVE DEMO — MLflow, Pytest &amp; Patient SHAP (4:00 – 5:30)", s_h2))
    story.append(Paragraph("python -m mlflow ui --backend-store-uri sqlite:///mlflow.db --port 5000", s_code))
    story.append(Paragraph("python -m pytest tests/unit -v   # 43 / 43 passing", s_code))
    story.append(Paragraph("python -c \"import pandas as pd; from src.models.registry import load_trained_model; from src.models.feature_pipeline import get_feature_columns; from src.models.explainability import explain_patient; df = pd.read_parquet('data/processed/patient_features.parquet'); p = df[df['patient_id']=='NP-PT-00077']; m = load_trained_model(); print(explain_patient(m, p, get_feature_columns(), 'NP-PT-00077', top_k=3).model_dump_json(indent=2))\"", s_code))
    story.append(Paragraph("\"For silent progressor NP-PT-00077 (using only visits 1–3), XGBoost predicts 99.7% risk, driven by eGFR slope (-10.61), volatility (5.42), and total drop (-12.95), while active SGLT2i shows as protective.\"", s_quote))

    story.append(Paragraph("SLIDE 6 — What We Are Doing Next: Weeks 3 &amp; 4 (5:30 – 6:30)", s_h2))
    story.append(Paragraph("\"<b>Week 3 (Dec 18):</b> Connect LangGraph dynamic feature/triage workflow + KDIGO 2024 RAG citations + Kafka/PostgreSQL lab stream + FastAPI Nurse HIL (Human-in-the-Loop) APIs + probability calibration. <b>Week 4 (Dec 24–31):</b> Build React/TypeScript Nurse Approval Workbench (Worklist, slope charts, SHAP panel, Approve/Modify/Reject + audit log) and finalize TMP-AD-AD-5-002 Architecture Doc &amp; Pitch. Ma'am, we have two quick questions on Slide 6...\"", s_quote))

    story.append(Paragraph("2. Rapid-Fire Week 2 Q&amp;A Cheat Sheet", s_h1))
    qa_data = [
        [Paragraph("<b>If Padmavathi Asks...</b>", ParagraphStyle("th", fontName="Helvetica-Bold", fontSize=8.6, textColor=colors.white)),
         Paragraph("<b>Exact Answer</b>", ParagraphStyle("th", fontName="Helvetica-Bold", fontSize=8.6, textColor=colors.white))],
        [Paragraph("How did you prevent data leakage?", s_body),
         Paragraph("feature_pipeline.py uses holdout_last_visit=True: all 36 features come strictly from visits 1..(N-1) and exclude oracle columns (target_annual_slope, phenotype_ground_truth), verified by unit tests.", s_body)],
        [Paragraph("Why did KFRE get 0% early-stage recall?", s_body),
         Paragraph("Tangri 4-var KFRE predicts 5-year dialysis/failure (&gt;=3% cutoff) for Stage 3–5 patients. Early Stage 1–2 patients with eGFR 70–90 score &lt;1% even when dropping 11 mL/min/yr.", s_body)],
        [Paragraph("How will you fix the Male TPR gap?", s_body),
         Paragraph("Male ROC-AUC is 0.951, meaning ranking is strong and the gap comes from the single 0.35 cutoff. Week 3 adds Platt/isotonic calibration and subgroup threshold tuning.", s_body)],
    ]
    tbl = Table(qa_data, colWidths=[2.1 * inch, 5.3 * inch])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, ICE]),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(tbl)

    doc.build(story)
    print(f"[SUCCESS] Generated Week 2 PDF speaker guide: {out_pdf}")


if __name__ == "__main__":
    build_pdf()
