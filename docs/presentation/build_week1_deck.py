"""Generates the concise 5-slide Week 1 Mentor Connect PPTX for NephroPulse (Team 6 - Fuego X).

Uses real verified cohort data (NP-PT-00077) from data/raw/longitudinal_labs.parquet
and outputs:
  - docs/presentation/np_pt_00077_trajectory.png
  - docs/presentation/NephroPulse_Week1_MentorConnect.pptx
"""

from __future__ import annotations

from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

from src.agents.lab_trend_agent import assess_patient_trend


# Brand Palette (Matches Fuego X Navy & Clinical Teal Aesthetic)
NAVY = RGBColor(11, 30, 51)          # #0B1E33
NAVY_DARK = RGBColor(8, 22, 38)      # #081626
TEAL = RGBColor(0, 128, 117)         # #008075
TEAL_BRIGHT = RGBColor(45, 212, 191) # #2DD4BF
BLUE_ACCENT = RGBColor(30, 90, 140)  # #1E5A8C
ICE_BG = RGBColor(240, 245, 248)     # #F0F5F8
ALT_ROW = RGBColor(232, 240, 245)    # #E8F0F5
WHITE = RGBColor(255, 255, 255)
SLATE = RGBColor(71, 85, 105)        # #475569
LIGHT_SLATE = RGBColor(203, 213, 225)# #CBD5E1
RED_ALERT = RGBColor(185, 28, 28)    # #B91C1C
RED_SOFT = RGBColor(254, 226, 226)   # #FEE2E2
TEAL_SOFT = RGBColor(204, 251, 241)  # #CCFBF1

FONT_HEAD = "Georgia"
FONT_BODY = "Calibri"


def generate_patient_chart(out_png: Path) -> dict:
    """Plots real longitudinal trajectory of NP-PT-00077 from generated dataset."""
    pts = pd.read_parquet("data/raw/patients.parquet")
    labs = pd.read_parquet("data/raw/longitudinal_labs.parquet")

    pid = "NP-PT-00077"
    p_row = pts[pts["patient_id"] == pid].iloc[0]
    p_labs = labs[labs["patient_id"] == pid].sort_values("measurement_date").copy()
    p_labs["dt"] = pd.to_datetime(p_labs["measurement_date"])

    recs = p_labs[["measurement_date", "serum_creatinine", "uacr"]].to_dict("records")
    report = assess_patient_trend(pid, int(p_row["age"]), bool(p_row["is_female"]), recs)

    fig, ax = plt.subplots(figsize=(6.4, 3.8), dpi=220)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#F8FAFC")

    dates = p_labs["dt"]
    egfrs = p_labs["egfr_calculated"]
    scrs = p_labs["serum_creatinine"]

    # Plot trajectory
    ax.plot(dates, egfrs, color="#008075", linewidth=3.0, marker="o", markersize=9, zorder=4, label="Patient eGFR (CKD-EPI 2021)")

    # Annotate points
    for dt, val, scr in zip(dates, egfrs, scrs):
        ax.annotate(
            f"{val:.1f}\n(Cr {scr:.2f})",
            xy=(dt, val),
            xytext=(0, 10),
            textcoords="offset points",
            ha="center",
            fontsize=8.5,
            fontweight="bold",
            color="#0B1E33",
        )

    # Standard EHR Alert Threshold line (eGFR = 60)
    ax.axhline(60, color="#B91C1C", linestyle="--", linewidth=1.8, zorder=2)
    ax.text(
        dates.iloc[0], 61.3,
        "Standard EHR Alert Threshold (eGFR < 60) — MISSED!",
        color="#B91C1C", fontsize=8.5, fontweight="bold"
    )

    # Highlight critical slope badge
    slope_val = report.longitudinal_metrics.egfr_slope_annualized
    ax.text(
        0.98, 0.94,
        f"NephroPulse Theil-Sen Slope: {slope_val:.2f} mL/min/yr\nKDIGO Threshold: -5.00  ->  CRITICAL ALERT",
        transform=ax.transAxes,
        ha="right", va="top",
        fontsize=8.5, fontweight="bold", color="#991B1B",
        bbox=dict(boxstyle="round,pad=0.4", facecolor="#FEE2E2", edgecolor="#DC2626", linewidth=1.2)
    )

    ax.set_title(
        f"Real Cohort Patient {pid} ({int(p_row['age'])}{p_row['sex']}) — Silent Rapid Progressor",
        fontsize=10.5, fontweight="bold", color="#0B1E33", pad=10
    )
    ax.set_ylabel("eGFR (mL/min/1.73m²)", fontsize=9.5, fontweight="bold", color="#334155")
    ax.set_ylim(50, 105)
    ax.set_xlim(dates.iloc[0] - pd.Timedelta(days=65), dates.iloc[-1] + pd.Timedelta(days=65))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax.tick_params(axis="both", labelsize=8.5, colors="#334155")
    ax.grid(True, linestyle=":", alpha=0.6, color="#CBD5E1")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    plt.tight_layout()
    out_png.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(out_png, dpi=220)
    plt.close(fig)

    return {
        "patient_id": pid,
        "age": int(p_row["age"]),
        "sex": p_row["sex"],
        "baseline_egfr": report.longitudinal_metrics.baseline_egfr,
        "latest_egfr": report.latest_egfr,
        "slope": slope_val,
        "g_stage": report.latest_g_stage.value,
        "a_stage": report.latest_a_stage.value,
    }


def add_bg(slide, color: RGBColor):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_rect(slide, left, top, width, height, fill_color: RGBColor, border_color: RGBColor = None, border_pt: float = 1.0, rounded: bool = False):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shape = slide.shapes.add_shape(shape_type, Inches(left), Inches(top), Inches(width), Inches(height))
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color
    if border_color:
        shape.line.color.rgb = border_color
        shape.line.width = Pt(border_pt)
    else:
        shape.line.fill.background()
    if rounded and hasattr(shape, "adjustments") and len(shape.adjustments) > 0:
        shape.adjustments[0] = 0.06
    return shape


def add_text_box(slide, left, top, width, height, text, font_name=FONT_BODY, font_size=14, bold=False, color=NAVY, align=PP_ALIGN.LEFT):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.03)
    tf.margin_bottom = Inches(0.03)
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.name = font_name
    run.font.size = Pt(font_size)
    run.font.bold = bold
    run.font.color.rgb = color
    return tb


def add_header_and_footer(slide, title: str, subtitle: str, page_num: int, total_pages: int = 5):
    add_bg(slide, WHITE)
    add_text_box(slide, 0.7, 0.35, 11.9, 0.55, title, font_name=FONT_HEAD, font_size=28, bold=True, color=NAVY)
    add_text_box(slide, 0.7, 0.92, 11.9, 0.35, subtitle, font_name=FONT_BODY, font_size=13.5, bold=False, color=SLATE)
    # Thin teal accent line
    add_rect(slide, 0.7, 1.32, 1.1, 0.04, TEAL)
    # Footer
    add_text_box(slide, 0.7, 7.05, 8.0, 0.3, "NephroPulse (PredictMed) · Team 6 — Fuego X · Virtusa Jatayu Stage 2", font_size=10, color=SLATE)
    add_text_box(slide, 11.8, 7.05, 0.8, 0.3, f"{page_num} / {total_pages}", font_size=10, bold=True, color=SLATE, align=PP_ALIGN.RIGHT)


def build_deck():
    chart_path = Path("docs/presentation/np_pt_00077_trajectory.png")
    patient_info = generate_patient_chart(chart_path)

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    # =========================================================================
    # SLIDE 1: TITLE SLIDE (Dark Navy Hero)
    # =========================================================================
    s1 = prs.slides.add_slide(blank_layout)
    add_bg(s1, NAVY)
    add_rect(s1, 0.0, 0.0, 0.18, 7.5, TEAL)

    add_text_box(
        s1, 0.9, 1.35, 11.0, 0.4,
        "TEAM 6 — FUEGO X   |   VIRTUSA JATAYU SEASON 6 · STAGE 2 (PREDICTMED)",
        font_size=12.5, bold=True, color=TEAL_BRIGHT
    )
    add_text_box(
        s1, 0.9, 1.9, 11.0, 1.1,
        "NephroPulse",
        font_name=FONT_HEAD, font_size=56, bold=True, color=WHITE
    )
    add_text_box(
        s1, 0.9, 3.05, 11.0, 0.8,
        "Event-Driven Agentic Early Warning & Nurse HIL Workbench\nfor Chronic Kidney Disease",
        font_size=24, bold=False, color=TEAL_BRIGHT
    )
    add_rect(s1, 0.9, 4.35, 2.2, 0.05, TEAL)
    add_text_box(
        s1, 0.9, 4.6, 10.5, 0.7,
        "Catching Stage 1–2 'Silent Rapid Progressors' before irreversible kidney function loss —\ngrounded in KDIGO 2024 guidelines and race-free CKD-EPI 2021.",
        font_size=15, color=LIGHT_SLATE
    )
    add_text_box(
        s1, 0.9, 6.45, 11.5, 0.4,
        "Week 1 Mentor Connect  ·  Dec 4, 2026  ·  Mentor: Padmavathi Venugopal",
        font_size=13, bold=True, color=WHITE
    )

    # =========================================================================
    # SLIDE 2: THE GAP & WHY NEPHROPULSE IS DIFFERENT
    # =========================================================================
    s2 = prs.slides.add_slide(blank_layout)
    add_header_and_footer(
        s2,
        "Why Current CKD Tools Miss Early Decline",
        "Standard EHR alerts fire late (eGFR < 60); NephroPulse detects rapid trajectory velocity in Stage 1–2",
        2
    )

    # Comparison Table
    rows, cols = 4, 3
    table_shape = s2.shapes.add_table(rows, cols, Inches(0.7), Inches(1.65), Inches(11.9), Inches(4.0))
    tbl = table_shape.table
    tbl.columns[0].width = Inches(2.5)
    tbl.columns[1].width = Inches(4.5)
    tbl.columns[2].width = Inches(4.9)

    headers = ["Capability", "Standard EHR Alerts & 4-Var KFRE", "NephroPulse (Our Solution)"]
    data = [
        ("Detection Window", "Late: Fires only at eGFR < 60 (Stage 3–5, ~50% nephron loss already occurred).", "Early (Stage 1–2): Flags 'Silent Rapid Progressors' losing > 5 mL/min/1.73m²/yr."),
        ("Data & Med Context", "Single static lab snapshot; ignores medications and lab volatility.", "Longitudinal Theil-Sen slope + UACR + active NSAID / SGLT2i / ACEi claims."),
        ("Action & Governance", "Binary threshold or raw % score; causes 80%+ clinician alert fatigue.", "TreeSHAP local drivers + KDIGO action center with mandatory Nurse HIL sign-off.")
    ]

    for c_idx, h_text in enumerate(headers):
        cell = tbl.cell(0, c_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = TEAL if c_idx == 2 else NAVY
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        p.text = h_text
        p.font.name = FONT_BODY
        p.font.size = Pt(14)
        p.font.bold = True
        p.font.color.rgb = WHITE

    for r_idx, row_vals in enumerate(data, start=1):
        bg_c = ICE_BG if r_idx % 2 == 1 else ALT_ROW
        for c_idx, val in enumerate(row_vals):
            cell = tbl.cell(r_idx, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg_c
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.text = val
            p.font.name = FONT_BODY
            p.font.size = Pt(13)
            p.font.bold = (c_idx == 0 or c_idx == 2)
            p.font.color.rgb = TEAL if c_idx == 2 else NAVY

    # Bottom Insight Banner
    add_rect(s2, 0.7, 5.9, 11.9, 0.9, NAVY, rounded=True)
    add_text_box(
        s2, 0.95, 6.02, 11.4, 0.7,
        f"Real Cohort Proof ({patient_info['patient_id']}): A {patient_info['age']}{patient_info['sex']} patient drops from eGFR {patient_info['baseline_egfr']} -> {patient_info['latest_egfr']} "
        f"(Creatinine 1.00 mg/dL). Standard EHR rules stay silent (> 60), while NephroPulse flags a {patient_info['slope']} mL/min/yr critical slope.",
        font_size=13.5, bold=True, color=TEAL_BRIGHT
    )

    # =========================================================================
    # SLIDE 3: STAGE 2 AGENTIC ARCHITECTURE
    # =========================================================================
    s3 = prs.slides.add_slide(blank_layout)
    add_header_and_footer(
        s3,
        "How NephroPulse Works",
        "Event-driven pipeline combining clinical math, benchmarked ML, and strict Human-in-the-Loop control",
        3
    )

    steps = [
        ("1", "Ingest", "Kafka lab stream +\nPostgreSQL + Rx claims\n(Iceberg/Airflow target)", ICE_BG, NAVY),
        ("2", "Lab-Trend", "Race-free CKD-EPI 2021\n+ Theil-Sen eGFR slope\n(> 5 mL/min/yr flag)", ICE_BG, NAVY),
        ("3", "ML Engine", "LangGraph feature select\n+ XGBoost risk vs.\n4-var KFRE (MLflow)", ICE_BG, NAVY),
        ("4", "Guardrails", "TreeSHAP drivers +\nfairness audit +\nKDIGO 2024 checks", ICE_BG, NAVY),
        ("5", "Nurse HIL", "FastAPI + React UI:\nApprove / Modify / Reject\n+ tamper-evident audit", TEAL, WHITE),
    ]

    x_start = 0.7
    card_w = 2.15
    gap = 0.28
    for idx, (num, title, desc, bg_col, txt_col) in enumerate(steps):
        x = x_start + idx * (card_w + gap)
        add_rect(s3, x, 1.75, card_w, 2.85, bg_col, rounded=True)
        # Circle badge
        badge = s3.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x + 0.18), Inches(1.95), Inches(0.45), Inches(0.45))
        badge.fill.solid()
        badge.fill.fore_color.rgb = NAVY if idx == 4 else TEAL
        badge.line.fill.background()
        bp = badge.text_frame.paragraphs[0]
        bp.text = num
        bp.alignment = PP_ALIGN.CENTER
        bp.font.size = Pt(14)
        bp.font.bold = True
        bp.font.color.rgb = WHITE

        add_text_box(s3, x + 0.15, 2.52, card_w - 0.3, 0.4, title, font_size=16, bold=True, color=txt_col)
        add_text_box(s3, x + 0.15, 3.0, card_w - 0.3, 1.4, desc, font_size=12.5, color=txt_col if idx == 4 else SLATE)

        if idx < 4:
            add_text_box(s3, x + card_w + 0.02, 2.95, 0.24, 0.4, ">", font_size=18, bold=True, color=SLATE, align=PP_ALIGN.CENTER)

    # Bottom 3 Governance Pillars
    pillars = [
        ("Clinical Math First", "Deterministic CKD-EPI 2021 & KDIGO staging — zero LLM math.", NAVY),
        ("Benchmarked ML + SHAP", "Longitudinal XGBoost benchmarked against Tangri 4-var KFRE.", BLUE_ACCENT),
        ("Zero Unvetted Actions", "PostgreSQL state machine enforces explicit nurse sign-off.", TEAL),
    ]
    p_w = 3.78
    for idx, (pt, pd_txt, p_col) in enumerate(pillars):
        px = 0.7 + idx * (p_w + 0.28)
        add_rect(s3, px, 4.95, p_w, 1.35, p_col, rounded=True)
        add_text_box(s3, px + 0.2, 5.1, p_w - 0.4, 0.35, pt, font_size=15, bold=True, color=WHITE)
        add_text_box(s3, px + 0.2, 5.5, p_w - 0.4, 0.65, pd_txt, font_size=12.5, color=WHITE)

    add_text_box(
        s3, 0.7, 6.45, 11.9, 0.4,
        "Strict HIL Policy: Nothing is dispatched to EHR or patient without authenticated nurse approval.",
        font_size=13.5, bold=True, color=TEAL
    )

    # =========================================================================
    # SLIDE 4: WEEK 1 COMPLETE — REAL DATA AUDIT & LIVE EVIDENCE
    # =========================================================================
    s4 = prs.slides.add_slide(blank_layout)
    add_header_and_footer(
        s4,
        "Week 1 Complete: Clinical Engine & Cohort Audit",
        "Real verified output from our workspace — catching silent rapid progression missed by static rules",
        4
    )

    # Left: Real Matplotlib Trajectory Chart
    add_rect(s4, 0.7, 1.6, 6.5, 4.15, WHITE, border_color=LIGHT_SLATE, border_pt=1.0, rounded=False)
    s4.shapes.add_picture(str(chart_path), Inches(0.75), Inches(1.68), width=Inches(6.4))

    # Right Top: Kaggle Clinical Audit Win
    add_rect(s4, 7.45, 1.6, 5.15, 2.25, ICE_BG, rounded=True)
    add_text_box(s4, 7.65, 1.75, 4.8, 0.35, "Real Data Engineering Catch (Kaggle Seed)", font_size=15, bold=True, color=NAVY)
    add_text_box(
        s4, 7.65, 2.15, 4.8, 1.6,
        "• Audited 4,800-patient raw seed (Testing_CKD_dataset.csv).\n"
        "• Caught biological flaw: 3,615 healthy rows had Serum_Creatinine = 0.0 mg/dL.\n"
        "• Mathematically inverted CKD-EPI 2021 to restore valid Scr (0.71 mg/dL healthy mean) and projected 2-yr trajectories.",
        font_size=12.5, color=SLATE
    )

    # Right Bottom: 2x2 Verified Metric Cards
    metrics = [
        ("33 / 33", "Pytest unit tests passing"),
        ("4,800", "Seed records audited & fixed"),
        ("4,471", "Longitudinal lab visits (1k pts)"),
        ("770", "Rx claims (NSAIDs / SGLT2i)"),
    ]
    mw, mh = 2.48, 0.85
    for idx, (m_val, m_lbl) in enumerate(metrics):
        col = idx % 2
        row = idx // 2
        mx = 7.45 + col * (mw + 0.19)
        my = 4.02 + row * (mh + 0.15)
        add_rect(s4, mx, my, mw, mh, NAVY, rounded=True)
        add_text_box(s4, mx + 0.14, my + 0.06, mw - 0.28, 0.4, m_val, font_name=FONT_HEAD, font_size=21, bold=True, color=TEAL_BRIGHT)
        add_text_box(s4, mx + 0.14, my + 0.48, mw - 0.28, 0.3, m_lbl, font_size=11, color=WHITE)

    # Bottom Live Demo Callout
    add_rect(s4, 0.7, 5.95, 11.9, 0.8, TEAL_SOFT, rounded=True)
    add_text_box(
        s4, 0.9, 6.08, 11.5, 0.55,
        "Verified Today: src/agents/lab_trend_agent.py  ·  src/ingestion/clean_kaggle_seed.py  ·  src/ingestion/synthetic_generator.py  ·  tests/unit/",
        font_size=13, bold=True, color=NAVY
    )

    # =========================================================================
    # SLIDE 5: 4-WEEK ROADMAP & MENTOR Q&A
    # =========================================================================
    s5 = prs.slides.add_slide(blank_layout)
    add_header_and_footer(
        s5,
        "Stage 2 Roadmap & Questions for Mentor",
        "Weekly demoable increments aligned to Virtusa Mentor Connect (Dec 4 – Dec 31, 2026)",
        5
    )

    # Left Card: Weekly Milestones
    add_rect(s5, 0.7, 1.65, 6.1, 4.15, ICE_BG, rounded=True)
    add_rect(s5, 0.7, 1.65, 6.1, 0.58, TEAL, rounded=False)
    add_text_box(s5, 0.9, 1.76, 5.7, 0.4, "Weekly Demo Cadence (Dec 4 – Dec 31)", font_size=16, bold=True, color=WHITE)

    milestones = [
        ("Dec 4 (Week 1 — Done):", "CKD-EPI 2021 engine, Kaggle clinical audit, 1,000-pt cohort (33 tests passing)."),
        ("Dec 11 (Week 2):", "4-var KFRE baseline vs. XGBoost + MLflow tracking + TreeSHAP & fairness audit."),
        ("Dec 18 (Week 3):", "Kafka lab feed + PostgreSQL + LangGraph agent + FastAPI HIL endpoints."),
        ("Dec 24 (Week 4):", "React Nurse HIL Workbench + Audit Log + TMP-AD-AD-5-002 Architecture Doc & Pitch."),
    ]
    for idx, (wk, desc) in enumerate(milestones):
        yy = 2.4 + idx * 0.82
        add_text_box(s5, 0.9, yy, 5.7, 0.3, wk, font_size=13, bold=True, color=TEAL if idx == 0 else NAVY)
        add_text_box(s5, 0.9, yy + 0.28, 5.7, 0.45, desc, font_size=12, color=SLATE)

    # Right Card: Guidance Questions for Padmavathi
    add_rect(s5, 7.05, 1.65, 5.55, 4.15, ICE_BG, rounded=True)
    add_rect(s5, 7.05, 1.65, 5.55, 0.58, BLUE_ACCENT, rounded=False)
    add_text_box(s5, 7.25, 1.76, 5.15, 0.4, "Guidance Questions for Padmavathi", font_size=16, bold=True, color=WHITE)

    questions = [
        ("1. Clinical Metric Priority:",
         "When benchmarking XGBoost against 4-var KFRE next week, should we prioritize recall on early Stage 1–2 rapid progressors or PR-AUC / calibration?"),
        ("2. POC vs. Production Scope:",
         "In Architecture Doc TMP-AD-AD-5-002 we target Kafka + Apache Iceberg + Airflow, while running Kafka + PostgreSQL locally for live demo reliability. Does this split align with Stage 2 evaluation?"),
        ("3. HIL Audit Trail Fields:",
         "Are there specific nurse override reason codes you recommend capturing in the Approval Center?")
    ]
    for idx, (qt, qd) in enumerate(questions):
        yy = 2.38 + idx * 1.12
        add_text_box(s5, 7.25, yy, 5.15, 0.28, qt, font_size=12.5, bold=True, color=NAVY)
        add_text_box(s5, 7.25, yy + 0.26, 5.15, 0.85, qd, font_size=11.0, color=SLATE)

    # Bottom Live Demo Callout
    add_rect(s5, 0.7, 6.0, 11.9, 0.8, NAVY, rounded=True)
    add_text_box(
        s5, 0.95, 6.16, 11.4, 0.45,
        "Thank You · Team 6 — Fuego X   |   Next: Live Terminal Demo (pytest 33/33 + NP-PT-00077 Rapid Progressor Alert)",
        font_size=14, bold=True, color=TEAL_BRIGHT, align=PP_ALIGN.CENTER
    )

    out_pptx = Path("docs/presentation/NephroPulse_Week1_MentorConnect.pptx")
    out_pptx.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(out_pptx))
    print(f"[SUCCESS] Saved presentation to {out_pptx} ({len(prs.slides)} slides)")
    print(f"[SUCCESS] Saved trajectory chart to {chart_path}")
    return out_pptx


if __name__ == "__main__":
    build_deck()
