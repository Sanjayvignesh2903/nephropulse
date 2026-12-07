"""Builds a clean, print-ready PDF Speaker & Q&A Guide using ReportLab (with bracketed full forms)."""

from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Table,
    TableStyle,
    HRFlowable,
)

NAVY = colors.HexColor("#0B1E33")
TEAL = colors.HexColor("#008075")
SLATE = colors.HexColor("#334155")
ICE = colors.HexColor("#F0F5F8")
BORDER = colors.HexColor("#CBD5E1")


def build_pdf():
    out_pdf = Path("docs/presentation/NephroPulse_Week1_Speaker_Guide.pdf")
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
    s_title = ParagraphStyle("NPTitle", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=17.5, textColor=NAVY, alignment=0, spaceAfter=4)
    s_sub = ParagraphStyle("NPSub", parent=styles["Normal"], fontName="Helvetica", fontSize=9, textColor=TEAL, spaceAfter=8)
    s_h1 = ParagraphStyle("NPH1", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=12, textColor=NAVY, spaceBefore=9, spaceAfter=4)
    s_h2 = ParagraphStyle("NPH2", parent=styles["Heading3"], fontName="Helvetica-Bold", fontSize=10, textColor=TEAL, spaceBefore=6, spaceAfter=3)
    s_body = ParagraphStyle("NPBody", parent=styles["Normal"], fontName="Helvetica", fontSize=9, leading=13, textColor=SLATE, spaceAfter=3)
    s_quote = ParagraphStyle("NPQuote", parent=styles["Normal"], fontName="Helvetica", fontSize=9, leading=13, textColor=NAVY, leftIndent=8, rightIndent=8, backColor=ICE, borderPadding=5, spaceAfter=5)
    s_code = ParagraphStyle("NPCode", parent=styles["Code"], fontName="Courier", fontSize=7.8, leading=10.5, textColor=NAVY, backColor=colors.HexColor("#E2E8F0"), leftIndent=8, rightIndent=8, borderPadding=5, spaceAfter=4)

    story = []

    story.append(Paragraph("NephroPulse (PredictMed) — Week 1 Speaker &amp; Mentor Guide", s_title))
    story.append(Paragraph("Team 6: Fuego X  |  Virtusa Jatayu Season 6 (Stage 2)  |  Dec 4, 2026 · 3:00–4:00 PM IST (Indian Standard Time)  |  Mentor: Padmavathi Venugopal", s_sub))
    story.append(HRFlowable(width="100%", thickness=1.5, color=TEAL, spaceAfter=7))

    # Section 1
    story.append(Paragraph("1. Pre-Call Rules &amp; What Virtusa Expects Today", s_h1))
    story.append(Paragraph("• <b>Join by 2:55 PM on a laptop</b> with camera/mic and <b>exact registered full names</b> (missing 2 sessions = disqualification).", s_body))
    story.append(Paragraph("• <b>Week 1 Mentor Focus:</b> Padmavathi is checking for (1) real data/code ownership vs. slides, (2) clinical differentiation on Stage 1–2 silent progressors vs. static <b>EHR (Electronic Health Record)</b> rules &amp; <b>KFRE (Kidney Failure Risk Equation)</b>, (3) Nurse <b>HIL (Human-in-the-Loop)</b> safety awareness, and (4) honest scope separation (Week 1 done vs. Weeks 2–4 <b>ML (Machine Learning)</b> / <b>UI (User Interface)</b>).", s_body))

    # Section 2
    story.append(Paragraph("2. Word-for-Word Speaking Script (~6.5 Min Talk + Live Demo)", s_h1))

    slides = [
        ("SLIDE 1 — Title (0:00 – 0:30)",
         "\"Good afternoon Padmavathi ma'am and everyone. We are <b>Team 6 — Fuego X</b>, presenting <b>NephroPulse</b>, our Stage 2 solution for <b>PredictMed (Use Case 2)</b>. NephroPulse is an event-driven, agentic early-warning system and Nurse <b>HIL (Human-in-the-Loop)</b> workbench for <b>CKD (Chronic Kidney Disease)</b>. Our core goal is to catch <b>Stage 1 and Stage 2 silent rapid progressors</b> before irreversible kidney damage happens.\""),
        ("SLIDE 2 — Why Current CKD (Chronic Kidney Disease) Tools Miss Early Decline (0:30 – 1:45)",
         "\"Standard <b>EHR (Electronic Health Record)</b> alerts and the 4-variable <b>KFRE (Kidney Failure Risk Equation)</b> baseline have three major gaps: First, <b>late detection</b>—they wait until <b>eGFR (estimated Glomerular Filtration Rate)</b> drops below 60, after ~50% nephron loss. Second, <b>static snapshots</b>—they ignore trajectory velocity, <b>UACR (Urine Albumin-to-Creatinine Ratio)</b>, and medications like <b>NSAIDs (Non-Steroidal Anti-Inflammatory Drugs)</b> or <b>SGLT2i (Sodium-Glucose Cotransporter-2 Inhibitors)</b> and <b>ACEi (Angiotensin-Converting Enzyme Inhibitors)</b>. Third, <b>alert fatigue</b>. Look at patient <b>NP-PT-00077</b>: her eGFR dropped from 89.4 to 67.4 with <b>Scr (Serum Creatinine)</b> 1.00 mg/dL. Standard rules stay silent because 67.4 is above 60, whereas NephroPulse flags her <b>-11.49 mL/min/yr</b> slope immediately.\""),
        ("SLIDE 3 — How NephroPulse Works (1:45 – 3:00)",
         "\"Our Stage 2 pipeline has five steps: (1) <b>Ingest</b> via <b>Kafka (Distributed Event Streaming)</b> lab streams, <b>PostgreSQL (Relational Database)</b>, and <b>Rx (Prescription / Pharmacy)</b> claims—with <b>Apache Iceberg (Open Lakehouse Table Format)</b> and <b>Airflow (Workflow Orchestrator)</b> mapped for enterprise scale in <b>TMP-AD-AD-5-002 (Virtusa Architecture Document)</b>. (2) <b>Lab-Trend Agent</b> computes race-free <b>CKD-EPI 2021 (Chronic Kidney Disease Epidemiology Collaboration)</b> eGFR and <b>Theil-Sen (Robust Median Slope Regression)</b> (&gt; 5 mL/min/yr <b>KDIGO (Kidney Disease: Improving Global Outcomes)</b> threshold). (3) <b>ML (Machine Learning) Engine</b> uses <b>LangGraph (Multi-Agent Orchestration Framework)</b> feature selection and <b>XGBoost (eXtreme Gradient Boosting)</b> benchmarked against 4-var KFRE in <b>MLflow (ML Experiment Tracking)</b>. (4) <b>Guardrails</b> combine <b>TreeSHAP (Tree SHapley Additive exPlanations)</b> drivers, fairness checks, and deterministic KDIGO rules—<b>LLMs (Large Language Models)</b> never alter scores. (5) <b>Nurse HIL Workbench</b> uses <b>FastAPI (Python Web API Framework)</b> and <b>React (TypeScript UI Library)</b> so zero actions dispatch without explicit nurse approval.\""),
        ("SLIDE 4 — Week 1 Complete &amp; Kaggle Data Audit (3:00 – 4:30)",
         "\"In Week 1, we locked down clinical math and data engineering first. Auditing our 4,800-patient Kaggle <b>CKD (Chronic Kidney Disease)</b> seed, we caught a critical bug: <b>all 3,615 healthy rows had Serum Creatinine = 0.0 mg/dL</b>, which is biologically impossible. We mathematically inverted <b>CKD-EPI 2021</b> to restore valid creatinine (0.71 mg/dL healthy mean) and generated <b>1,000 patients across 4,471 longitudinal visits and 770 Rx (Pharmacy) claims</b>. All <b>33 out of 33</b> <b>pytest (Python Testing Framework)</b> unit tests are passing.\""),
    ]
    for hdr, txt in slides:
        story.append(Paragraph(hdr, s_h2))
        story.append(Paragraph(txt, s_quote))

    story.append(Paragraph("LIVE TERMINAL DEMO — PowerShell (4:30 – 5:45)", s_h2))
    story.append(Paragraph("python -m pytest tests/unit -v", s_code))
    story.append(Paragraph("python -c \"import pandas as pd; from src.agents.lab_trend_agent import assess_patient_trend; pts = pd.read_parquet('data/raw/patients.parquet'); labs = pd.read_parquet('data/raw/longitudinal_labs.parquet'); p = pts[pts['patient_id']=='NP-PT-00077'].iloc[0]; p_labs = labs[labs['patient_id']=='NP-PT-00077'][['measurement_date','serum_creatinine','uacr']].to_dict('records'); print(assess_patient_trend('NP-PT-00077', int(p['age']), bool(p['is_female']), p_labs).model_dump_json(indent=2))\"", s_code))
    story.append(Paragraph("\"Passing patient NP-PT-00077's 4 visits into assess_patient_trend returns our structured <b>Pydantic (Data Validation Schema)</b> alert: Theil-Sen slope -11.49, <b>KDIGO</b> stage <b>G2/A2 (GFR Stage 2 / Albuminuria Stage 2)</b>, and CRITICAL KDIGO ALERT.\"", s_quote))

    story.append(Paragraph("SLIDE 5 — Roadmap &amp; Questions for Padmavathi (5:45 – 6:30)", s_h2))
    story.append(Paragraph("\"Next week (Dec 11) we deliver 4-var <b>KFRE (Kidney Failure Risk Equation)</b> vs. <b>XGBoost (eXtreme Gradient Boosting)</b> in <b>MLflow</b> + <b>TreeSHAP</b>; Dec 18 <b>Kafka</b> + <b>PostgreSQL</b> + <b>LangGraph</b> + <b>FastAPI HIL (Human-in-the-Loop) API (Application Programming Interface)</b>; Dec 24 <b>React</b> Nurse Workbench + <b>TMP-AD-AD-5-002</b>. Before we close, ma'am, we have two quick questions from Slide 5...\"", s_quote))

    # Section 3: Q&A Table
    story.append(Paragraph("3. Rapid-Fire Mentor Q&amp;A (Questions and Answers) Cheat Sheet", s_h1))
    qa_data = [
        [Paragraph("<b>If Padmavathi Asks...</b>", ParagraphStyle("th", fontName="Helvetica-Bold", fontSize=8.8, textColor=colors.white)),
         Paragraph("<b>Exact Answer</b>", ParagraphStyle("th", fontName="Helvetica-Bold", fontSize=8.8, textColor=colors.white))],
        [Paragraph("Why generate longitudinal data instead of using Kaggle directly?", s_body),
         Paragraph("Public Kaggle <b>CKD (Chronic Kidney Disease)</b> datasets are single-row static snapshots with no visit dates. We used the 4,800-patient Kaggle dataset as our empirical anchor (after fixing its 0.0 mg/dL creatinine bug) and projected 2-year longitudinal visits on top.", s_body)],
        [Paragraph("What is your ML (Machine Learning) accuracy / AUC (Area Under the Curve) right now?", s_body),
         Paragraph("Week 1 locked down clinical ground truth first (<b>CKD-EPI 2021</b>, <b>KDIGO</b> staging, 33 unit tests). Week 2 (Dec 11) benchmarks <b>XGBoost (eXtreme Gradient Boosting)</b> <b>PR-AUC (Precision-Recall Area Under the Curve)</b> and <b>ROC-AUC (Receiver Operating Characteristic AUC)</b> against 4-var <b>KFRE</b> in <b>MLflow</b>.", s_body)],
        [Paragraph("Why LangGraph instead of simple Python?", s_body),
         Paragraph("Clinical math stays 100% deterministic in Python (no <b>LLM (Large Language Model)</b> math). <b>LangGraph (Agentic Workflow Framework)</b> orchestrates dynamic feature selection across labs/meds, ML scoring, and KDIGO guardrails before nurse <b>HIL (Human-in-the-Loop)</b> queueing.", s_body)],
        [Paragraph("Why mention Iceberg/Airflow if not run locally?", s_body),
         Paragraph("<b>TMP-AD-AD-5-002 (Architecture Document)</b> documents <b>Apache Iceberg</b> (for <b>ACID (Atomicity, Consistency, Isolation, Durability)</b> tables) and <b>Airflow</b> (for <b>ETL (Extract, Transform, Load)</b>) for enterprise production scale; <b>Kafka + PostgreSQL</b> locally keeps the Stage 2 <b>POC (Proof of Concept)</b> lean and 100% reliable for live demos.", s_body)],
    ]
    tbl = Table(qa_data, colWidths=[2.3 * inch, 5.1 * inch])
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
    print(f"[SUCCESS] Generated PDF speaker guide with full forms: {out_pdf}")


if __name__ == "__main__":
    build_pdf()
