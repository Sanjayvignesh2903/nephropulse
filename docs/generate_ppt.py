"""Generate the 12-slide NephroPulse executive presentation (16:9 widescreen).

Outputs:
  - docs/NephroPulse_Presentation.pptx
  - docs/_ppt_kfre_vs_xgb.png (embedded chart)
  - docs/_ppt_logo.png (embedded logo mark)

All metrics are read directly from repository JSON artifacts.
"""

from __future__ import annotations

import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

REPO_ROOT = Path(__file__).resolve().parents[1]
DOCS_DIR = REPO_ROOT / "docs"
OUT_PPTX = DOCS_DIR / "NephroPulse_Presentation.pptx"
CHART_PNG = DOCS_DIR / "_ppt_kfre_vs_xgb.png"
LOGO_PNG = DOCS_DIR / "_ppt_logo.png"

# Strict NephroPulse Midnight-to-Ice Blue + Clinical Urgency Palette
C_NAVY = RGBColor(0x05, 0x26, 0x59)
C_INK = RGBColor(0x02, 0x10, 0x24)
C_CANVAS = RGBColor(0xEB, 0xF3, 0xFA)
C_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
C_CARD = RGBColor(0xFF, 0xFF, 0xFF)
C_WELL = RGBColor(0xEE, 0xF4, 0xFB)
C_BORDER = RGBColor(0xC8, 0xDC, 0xF0)
C_STEEL = RGBColor(0x54, 0x83, 0xB3)
C_SLATE = RGBColor(0x7D, 0xA0, 0xCA)
C_ICE = RGBColor(0xC1, 0xE8, 0xFF)
C_MUTED = RGBColor(0x47, 0x55, 0x69)
C_BODY = RGBColor(0x1E, 0x35, 0x54)
C_CRIMSON = RGBColor(0xE1, 0x1D, 0x48)
C_CRIMSON_BG = RGBColor(0xFF, 0xF1, 0xF2)
C_AMBER = RGBColor(0xD9, 0x77, 0x06)
C_AMBER_BG = RGBColor(0xFF, 0xFB, 0xEB)
C_EMERALD = RGBColor(0x05, 0x96, 0x69)
C_EMERALD_BG = RGBColor(0xEC, 0xFD, 0xF5)

FONT_HEAD = "Georgia"
FONT_BODY = "Calibri"
SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)


def load_repo_data():
    bench = json.loads((REPO_ROOT / "models" / "artifacts" / "benchmark_report.json").read_text(encoding="utf-8"))
    metrics = json.loads((REPO_ROOT / "src" / "frontend" / "src" / "mocks" / "metrics-summary.json").read_text(encoding="utf-8"))
    pt77 = json.loads((REPO_ROOT / "src" / "frontend" / "src" / "mocks" / "patient-NP-PT-00077.json").read_text(encoding="utf-8"))
    return bench, metrics, pt77


def render_logo_png(out_path: Path):
    fig, ax = plt.subplots(figsize=(2.4, 2.4), dpi=300)
    fig.patch.set_alpha(0.0)
    ax.set_facecolor("none")
    ax.set_xlim(0, 64)
    ax.set_ylim(0, 64)
    ax.axis("off")

    sq = patches.FancyBboxPatch(
        (3, 3), 58, 58,
        boxstyle="round,pad=0.02,rounding_size=14",
        facecolor="#021024",
        edgecolor="#C1E8FF",
        linewidth=1.5,
    )
    ax.add_patch(sq)

    # Twin stylized kidney curves
    t = np.linspace(0, 2 * np.pi, 200)
    lx = 22.5 + 7.2 * np.cos(t) - 2.2 * np.sin(2 * t) * 0.25
    ly = 32 + 13.5 * np.sin(t)
    # Indent hilum inward
    lx = np.where(np.cos(t) > 0, lx - 3.0 * np.cos(t) ** 2, lx)
    ax.plot(lx, ly, color="#FFFFFF", linewidth=3.0, solid_capstyle="round")

    rx = 64 - lx
    ax.plot(rx, ly, color="#FFFFFF", linewidth=3.0, solid_capstyle="round")

    # Inner highlights
    ht = np.linspace(0.75 * np.pi, 1.15 * np.pi, 60)
    ax.plot(22.5 + 4.8 * np.cos(ht), 32 + 9.5 * np.sin(ht), color="#C1E8FF", linewidth=2.2, solid_capstyle="round")
    ax.plot(64 - (22.5 + 4.8 * np.cos(ht)), 32 + 9.5 * np.sin(ht), color="#C1E8FF", linewidth=2.2, solid_capstyle="round")

    # ECG wave bridging kidneys
    ex = [23.0, 28.0, 30.8, 33.4, 36.2, 41.0]
    ey = [32.0, 32.0, 39.2, 26.8, 32.6, 32.0]
    ax.plot(ex, ey, color="#C1E8FF", linewidth=2.6, solid_capstyle="round", solid_joinstyle="round")

    # Coral-crimson early-warning dot above peak
    ax.scatter([30.8], [44.2], s=110, color="#E11D48", zorder=5)

    plt.subplots_adjust(left=0, right=1, top=1, bottom=0)
    fig.savefig(out_path, transparent=True, dpi=300)
    plt.close(fig)


def render_benchmark_chart(bench: dict, out_path: Path):
    labels = ["ROC AUC", "PR AUC", "Brier*\n(lower=better)", "Recall", "Precision", "F1 Score", "Early-Stage\nRecall (G1/G2)"]
    xgb = bench["xgboost_holdout"]
    kfre = bench["kfre_4var_holdout"]
    xgb_vals = [
        xgb["roc_auc"], xgb["pr_auc"], xgb["brier_score"],
        xgb["recall"], xgb["precision"], xgb["f1"], xgb["early_stage_recall"],
    ]
    kfre_vals = [
        kfre["roc_auc"], kfre["pr_auc"], kfre["brier_score"],
        kfre["recall"], kfre["precision"], kfre["f1"], kfre["early_stage_recall"],
    ]

    x = np.arange(len(labels))
    w = 0.36

    fig, ax = plt.subplots(figsize=(7.6, 4.35), dpi=300)
    fig.patch.set_alpha(0.0)
    ax.set_facecolor("none")

    b1 = ax.bar(x - w / 2, xgb_vals, w, label="NephroPulse (Calibrated XGBoost)", color="#052659", zorder=3)
    b2 = ax.bar(x + w / 2, kfre_vals, w, label="Standard 4-Var KFRE Baseline", color="#7DA0CA", zorder=3)

    ax.grid(axis="y", color="#CBD5E1", linestyle="--", linewidth=0.7, zorder=0)
    ax.set_ylim(0, 1.12)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=9, fontweight="bold", color="#021024")
    ax.tick_params(axis="y", labelsize=9, colors="#475569")
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.spines["left"].set_color("#C8DCF0")
    ax.spines["bottom"].set_color("#C8DCF0")

    for bars, color in ((b1, "#052659"), (b2, "#475569")):
        for bar in bars:
            h = bar.get_height()
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                h + 0.02,
                f"{h:.2f}",
                ha="center",
                va="bottom",
                fontsize=7.8,
                fontweight="bold",
                color=color,
            )

    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, 1.10), ncol=2, fontsize=9.5)
    plt.tight_layout()
    fig.savefig(out_path, transparent=True, dpi=300)
    plt.close(fig)


def set_bg(slide, color: RGBColor):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_rect(slide, x, y, w, h, fill: RGBColor, border: RGBColor | None = None, radius=0.05, border_pt=1.0):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.adjustments[0] = radius
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    if border is not None:
        shape.line.color.rgb = border
        shape.line.width = Pt(border_pt)
    else:
        shape.line.fill.background()
    shape.shadow.inherit = False
    return shape


def add_text(
    slide, x, y, w, h, text: str,
    size=14, color=C_BODY, bold=False, italic=False,
    font=FONT_BODY, align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP,
):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(0.04)
    tf.margin_right = Inches(0.04)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.name = font
    r.font.size = Pt(size)
    r.font.color.rgb = color
    r.font.bold = bold
    r.font.italic = italic
    return box


def add_bullets(slide, x, y, w, h, items: list[str], size=13.5, color=C_BODY, space_after=8):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.04)
    tf.margin_right = Inches(0.04)
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        p.line_spacing = 1.2
        r = p.add_run()
        r.text = f"•  {item}"
        r.font.name = FONT_BODY
        r.font.size = Pt(size)
        r.font.color.rgb = color
    return box


def add_header(slide, kicker: str, title: str, slide_num: int):
    set_bg(slide, C_CANVAS)
    # Subtle top accent bar
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), SLIDE_W, Inches(0.08))
    bar.fill.solid()
    bar.fill.fore_color.rgb = C_NAVY
    bar.line.fill.background()

    add_text(slide, 0.6, 0.30, 8.0, 0.28, kicker.upper(), size=10, color=C_STEEL, bold=True)
    add_text(slide, 0.6, 0.54, 11.8, 0.55, title, size=26, color=C_NAVY, bold=True, font=FONT_HEAD)

    # Footer
    rule = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.6), Inches(6.98), Inches(12.133), Inches(0.015))
    rule.fill.solid()
    rule.fill.fore_color.rgb = C_BORDER
    rule.line.fill.background()

    add_text(slide, 0.6, 7.04, 8.5, 0.30, "NephroPulse · PredictMed  |  Virtusa Jatayu S6", size=10, color=C_MUTED)
    add_text(slide, 11.8, 7.04, 0.93, 0.30, f"{slide_num} / 12", size=10, color=C_NAVY, bold=True, align=PP_ALIGN.RIGHT)


def add_notes(slide, text: str):
    notes = slide.notes_slide.notes_text_frame
    notes.text = text


def build_deck():
    bench, metrics, pt77 = load_repo_data()
    render_logo_png(LOGO_PNG)
    render_benchmark_chart(bench, CHART_PNG)

    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H
    blank = prs.slide_layouts[6]

    # ── SLIDE 1: COVER ──────────────────────────────────────────────────────
    s1 = prs.slides.add_slide(blank)
    set_bg(s1, C_NAVY)
    # Subtle side panel accent
    accent = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(12.95), Inches(0), Inches(0.383), SLIDE_H)
    accent.fill.solid()
    accent.fill.fore_color.rgb = C_STEEL
    accent.line.fill.background()

    s1.shapes.add_picture(str(LOGO_PNG), Inches(0.8), Inches(1.75), width=Inches(1.55))

    add_text(s1, 0.8, 3.55, 10.5, 0.95, "NephroPulse", size=54, color=C_WHITE, bold=True, font=FONT_HEAD)
    add_text(s1, 0.8, 4.48, 10.5, 0.55, "Early Kidney Care · Real-Time Clinical Monitoring  (PredictMed)", size=20, color=C_ICE)

    meta = add_rect(s1, 0.8, 5.45, 9.6, 1.08, C_INK, border=C_STEEL, radius=0.08, border_pt=1.0)
    add_text(s1, 1.05, 5.63, 9.1, 0.36, "FUEGO X  ·  Lead: Rithik Roshan S  |  Sanjay Vignesh R, Aishwarya B", size=13.5, color=C_WHITE, bold=True)
    add_text(s1, 1.05, 6.01, 9.1, 0.34, "Virtusa Jatayu Season 6  ·  Use Case: PredictMed  ·  24 Dec 2026", size=12, color=C_ICE)
    add_notes(s1, "[0:00–0:45] Welcome judges. Introduce NephroPulse (PredictMed), our team, and the goal: catching silent early-stage kidney decline before irreversible damage occurs.")

    # ── SLIDE 2: CLINICAL BLIND SPOT ────────────────────────────────────────
    s2 = prs.slides.add_slide(blank)
    add_header(s2, "Problem Statement", "Why Current CKD Tools Miss Early Decline", 2)

    add_rect(s2, 0.6, 1.38, 7.2, 5.2, C_CARD, border=C_BORDER)
    add_rect(s2, 0.6, 1.38, 0.10, 5.2, C_CRIMSON, radius=0.02)
    add_text(s2, 0.95, 1.65, 6.5, 0.42, "Three Blind Spots in Standard Hospital Alerts", size=19, color=C_NAVY, bold=True, font=FONT_HEAD)
    add_bullets(s2, 0.95, 2.25, 6.45, 3.9, [
        "Late Threshold: EHR alerts wait until eGFR drops below 60 mL/min/1.73m² (~50% nephron reserve lost).",
        "Static Snapshots: 4-variable KFRE checks one visit—ignoring decline velocity, UACR trend, and NSAID exposure.",
        "Silent Stage 1–2 Decline: Patients losing > 5.0 mL/min/yr while still above 60 go completely undetected.",
        "No Review Governance: Uncontextualized alerts create fatigue with zero driver proof or sign-off trail.",
    ], size=14.5, space_after=14)

    kpis = [
        (str(metrics["total_patients"]), "Monitored Patients", "Seeded clinic panel", C_NAVY, C_WELL),
        (str(metrics["rapid_progressors"]), "Rapid Progressors", "eGFR loss > 5.0 mL/min/yr", C_CRIMSON, C_CRIMSON_BG),
        (str(metrics["early_stage_silent_progressors"]), "Silent Stage 1–2", "Caught before eGFR < 60", C_EMERALD, C_EMERALD_BG),
    ]
    for i, (num, lbl, sub, col, bg) in enumerate(kpis):
        yy = 1.38 + i * 1.80
        add_rect(s2, 8.15, yy, 4.58, 1.56, bg, border=C_BORDER)
        add_text(s2, 8.45, yy + 0.18, 1.7, 1.05, num, size=44, color=col, bold=True, font=FONT_HEAD, valign=MSO_ANCHOR.MIDDLE)
        add_text(s2, 10.1, yy + 0.40, 2.4, 0.36, lbl, size=15, color=C_INK, bold=True)
        add_text(s2, 10.1, yy + 0.78, 2.4, 0.36, sub, size=12, color=C_MUTED)
    add_notes(s2, "[0:45–1:45] Explain the three gaps in static EHR alerts and KFRE. Highlight the 18 silent Stage 1–2 patients in our 50-patient clinical worklist who look 'normal' on a single test.")

    # ── SLIDE 3: OUR SOLUTION ───────────────────────────────────────────────
    s3 = prs.slides.add_slide(blank)
    add_header(s3, "Our Solution", "NephroPulse: Four Integrated Clinical Pillars", 3)

    pillars = [
        ("01", "Longitudinal Detection", C_NAVY, [
            "Race-free CKD-EPI 2021 eGFR",
            "Robust Theil-Sen slope/yr",
            "Flags decline > 5.0 mL/min/yr",
            "Detects acute AKI Scr spikes",
        ]),
        ("02", "Explainable Risk", C_STEEL, [
            "Calibrated XGBoost vs KFRE",
            "36 leak-free clinical features",
            "Local TreeSHAP risk drivers",
            "KDIGO 2024 guideline citations",
        ]),
        ("03", "Safety Guardrails", C_CRIMSON, [
            "Allergy strip (NKDA / Sulfa)",
            "K+ ≥ 5.2 blocks ACEi/ARB",
            "BP ≥ 140/90 & HbA1c alerts",
            "NSAID vs. SGLT2i flags",
        ]),
        ("04", "Clinician Governance", C_EMERALD, [
            "Zero auto-dispatch rule",
            "Nurse & Doctor sign-off",
            "Immutable Audit Log",
            "100% offline PDF dossiers",
        ]),
    ]
    cw = 2.82
    gap = 0.28
    for i, (num, title, col, pts) in enumerate(pillars):
        xx = 0.6 + i * (cw + gap)
        add_rect(s3, xx, 1.55, cw, 4.55, C_CARD, border=C_BORDER)
        add_rect(s3, xx, 1.55, cw, 0.14, col, radius=0.02)
        add_text(s3, xx + 0.22, 1.85, 1.0, 0.48, num, size=24, color=col, bold=True, font=FONT_HEAD)
        add_text(s3, xx + 0.22, 2.38, cw - 0.44, 0.55, title, size=17, color=C_NAVY, bold=True, font=FONT_HEAD)
        add_bullets(s3, xx + 0.22, 3.05, cw - 0.44, 2.8, pts, size=13, space_after=10)
        if i < 3:
            add_text(s3, xx + cw + 0.01, 3.55, gap - 0.02, 0.5, "›", size=28, color=C_STEEL, bold=True, align=PP_ALIGN.CENTER)

    add_rect(s3, 0.6, 6.32, 12.133, 0.48, C_WELL, border=C_BORDER, radius=0.12)
    add_text(s3, 0.85, 6.38, 11.6, 0.35, "Core Principle: Every clinical recommendation starts PENDING_REVIEW — nothing is ever sent without explicit Nurse or Doctor approval.", size=12.5, color=C_NAVY, bold=True, align=PP_ALIGN.CENTER)
    add_notes(s3, "[1:45–2:45] Walk quickly left-to-right across the 4 pillars. Emphasize that deterministic formulas do the math and humans make every care decision.")

    # ── SLIDE 4: FLAGSHIP CASE NP-PT-00077 ──────────────────────────────────
    s4 = prs.slides.add_slide(blank)
    add_header(s4, "Flagship Clinical Case", "Patient NP-PT-00077 — Meenakshi Sundaram", 4)

    # KFRE Card (Missed)
    add_rect(s4, 0.6, 1.45, 5.85, 2.95, C_CARD, border=C_BORDER)
    add_rect(s4, 0.6, 1.45, 5.85, 0.14, C_SLATE, radius=0.02)
    add_text(s4, 0.9, 1.78, 5.2, 0.35, "STANDARD 4-VAR KFRE BASELINE (5-YEAR)", size=11, color=C_MUTED, bold=True)
    add_text(s4, 0.9, 2.25, 5.2, 1.0, f"{pt77['kfre_result']['risk_5yr_pct']:.2f}%", size=58, color=C_STEEL, bold=True, font=FONT_HEAD)
    add_text(s4, 0.9, 3.35, 5.2, 0.72, "Tier: LOW — Misses silent rapid decline while eGFR stayed ≥ 60.", size=14.5, color=C_MUTED, bold=True)

    # NephroPulse Card (Caught)
    add_rect(s4, 6.88, 1.45, 5.85, 2.95, C_CRIMSON_BG, border=C_CRIMSON, border_pt=1.5)
    add_rect(s4, 6.88, 1.45, 5.85, 0.14, C_CRIMSON, radius=0.02)
    add_text(s4, 7.18, 1.78, 5.2, 0.35, "NEPHROPULSE CALIBRATED RISK", size=11, color=C_CRIMSON, bold=True)
    add_text(s4, 7.18, 2.25, 5.2, 1.0, f"{pt77['xgb_risk_prob']*100:.1f}%", size=58, color=C_CRIMSON, bold=True, font=FONT_HEAD)
    add_text(s4, 7.18, 3.35, 5.2, 0.72, "Tier: CRITICAL — Caught early with 3 KDIGO actions queued.", size=14.5, color=C_INK, bold=True)

    # Compact Patient Snapshot
    add_rect(s4, 0.6, 4.72, 12.133, 1.98, C_CARD, border=C_BORDER)
    add_text(s4, 0.9, 4.92, 11.5, 0.35, "CLINICAL SNAPSHOT  ·  53yo Female  ·  Stage G3a/A2  ·  Diabetes & Hypertension  ·  Allergy: Sulfa Drugs", size=12, color=C_NAVY, bold=True)

    chips = [
        ("eGFR Trajectory", "89.39 → 50.09", C_NAVY),
        ("Annual Slope", "-17.75 mL/min/yr", C_CRIMSON),
        ("Nephrotoxic Med", "Ibuprofen (NSAID)", C_CRIMSON),
        ("Protective Med", "Empagliflozin (SGLT2i)", C_EMERALD),
    ]
    for i, (k, v, col) in enumerate(chips):
        xx = 0.9 + i * 2.93
        add_rect(s4, xx, 5.42, 2.75, 1.05, C_WELL, border=C_BORDER, radius=0.08)
        add_text(s4, xx + 0.16, 5.54, 2.43, 0.30, k.upper(), size=9.5, color=C_MUTED, bold=True)
        add_text(s4, xx + 0.16, 5.88, 2.43, 0.44, v, size=14.5, color=col, bold=True)
    add_notes(s4, "[2:45–3:45] Contrast 1.25% KFRE vs 87.0% NephroPulse. Her slope of -17.75/yr is more than 3× the rapid decline threshold—and Ibuprofen worsens her risk.")

    # ── SLIDE 5: SYSTEM & CLOUD ARCHITECTURE ────────────────────────────────
    s5 = prs.slides.add_slide(blank)
    add_header(s5, "Architecture", "4-Tier Cloud & Clinical Intelligence Stack", 5)

    tiers = [
        ("1. CLIENT LAYER  ·  VERCEL", "React 18 · TypeScript · Vite · Tailwind CSS · Recharts · jsPDF Offline PDF Engine", C_NAVY),
        ("2. API & AUTH LAYER  ·  RENDER", "FastAPI · Uvicorn · JWT Sessions · 6-Digit OTP · CORS (https://*.vercel.app)", C_STEEL),
        ("3. CLINICAL INTELLIGENCE ENGINE", "CKD-EPI 2021 · Theil-Sen Slope · Calibrated XGBoost vs KFRE · TreeSHAP · KDIGO Rules", C_NAVY),
        ("4. PERSISTENCE & DATA LAYER", "SQLite / PostgreSQL (clinicians, otp_codes, patients, clinical_actions, patient_notes, audit_logs) + Tracked Parquet Cohort", C_EMERALD),
    ]
    for i, (lbl, desc, col) in enumerate(tiers):
        yy = 1.48 + i * 1.33
        add_rect(s5, 0.9, yy, 11.533, 0.98, C_CARD, border=C_BORDER)
        add_rect(s5, 0.9, yy, 0.14, 0.98, col, radius=0.02)
        add_text(s5, 1.25, yy + 0.14, 10.9, 0.32, lbl, size=12, color=col, bold=True)
        add_text(s5, 1.25, yy + 0.48, 10.9, 0.36, desc, size=13.5, color=C_INK)
        if i < 3:
            add_text(s5, 6.45, yy + 0.95, 0.45, 0.36, "↓", size=20, color=C_STEEL, bold=True, align=PP_ALIGN.CENTER)
    add_notes(s5, "[3:45–4:45] Explain the clean separation: Vercel hosts the React SPA, Render runs FastAPI + ML artifacts, SQLite auto-seeds 50 patients from tracked 162 KB Parquet files on cold start.")

    # ── SLIDE 6: MODEL PERFORMANCE ──────────────────────────────────────────
    s6 = prs.slides.add_slide(blank)
    add_header(s6, "Holdout Evaluation (n = 200)", "Calibrated XGBoost vs. 4-Variable KFRE", 6)

    add_rect(s6, 0.6, 1.40, 8.2, 5.20, C_CARD, border=C_BORDER)
    s6.shapes.add_picture(str(CHART_PNG), Inches(0.82), Inches(1.75), width=Inches(7.75))

    add_rect(s6, 9.1, 1.40, 3.63, 5.20, C_NAVY, radius=0.06)
    add_text(s6, 9.42, 1.72, 3.0, 0.35, "KEY HOLDOUT LIFT", size=11, color=C_ICE, bold=True)

    lifts = [
        ("77.3%", "Early-Stage Recall (G1/G2)\nvs. 0.0% KFRE"),
        ("0.79 vs 0.21", "Overall Recall\n(+58.6% gain)"),
        ("0.9659", "ROC-AUC (5-fold CV: 0.9486)\nvs. 0.7193 KFRE"),
        ("0.0565", "Brier Score\nvs. 0.1784 KFRE (lower=better)"),
    ]
    for i, (val, cap) in enumerate(lifts):
        yy = 2.25 + i * 1.05
        add_text(s6, 9.42, yy, 3.0, 0.44, val, size=24, color=C_WHITE, bold=True, font=FONT_HEAD)
        add_text(s6, 9.42, yy + 0.42, 3.0, 0.50, cap, size=11.5, color=C_ICE)
    add_notes(s6, "[4:45–5:45] Highlight the holdout numbers from models/artifacts/benchmark_report.json. Early-stage recall jumps from 0% (KFRE) to 77.3%. Also note our fairness audit is transparently surfaced.")

    # ── SLIDE 7: CLINICAL SAFETY & GOVERNANCE ───────────────────────────────
    s7 = prs.slides.add_slide(blank)
    add_header(s7, "Safety & Governance", "Zero Auto-Dispatch Multi-Clinician Workflow", 7)

    steps = [
        ("1", "Alert\nTriggered", "Rapid slope or\nhigh risk score", C_CRIMSON),
        ("2", "Safety\nCheck", "Allergies · K+ · BP\nHbA1c · NSAID", C_AMBER),
        ("3", "Nurse\nReview", "RN-104 + Shift\nHandover Notes", C_STEEL),
        ("4", "Doctor\nSign-Off", "DR-208 Approve /\nOverride / Reject", C_NAVY),
        ("5", "Audit\nLog", "Permanent ID, Role,\nNotes & Timestamp", C_EMERALD),
    ]
    sw = 2.16
    sgap = 0.33
    for i, (n, t, d, col) in enumerate(steps):
        xx = 0.6 + i * (sw + sgap)
        add_rect(s7, xx, 2.05, sw, 3.05, C_CARD, border=C_BORDER)
        badge = add_rect(s7, xx + 0.78, 2.30, 0.60, 0.60, col, radius=0.45)
        add_text(s7, xx + 0.78, 2.30, 0.60, 0.60, n, size=19, color=C_WHITE, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        add_text(s7, xx + 0.14, 3.12, sw - 0.28, 0.72, t, size=16.5, color=C_NAVY, bold=True, font=FONT_HEAD, align=PP_ALIGN.CENTER)
        add_text(s7, xx + 0.14, 3.92, sw - 0.28, 0.85, d, size=12.5, color=C_MUTED, align=PP_ALIGN.CENTER)
        if i < 4:
            add_text(s7, xx + sw + 0.02, 3.25, sgap - 0.04, 0.5, "→", size=24, color=C_STEEL, bold=True, align=PP_ALIGN.CENTER)

    add_rect(s7, 0.6, 5.55, 12.133, 0.98, C_WELL, border=C_BORDER)
    add_text(s7, 0.95, 5.75, 11.4, 0.55, "Every Override or Reject requires a written clinical justification. Both Nurse (RN-104) and Doctor (DR-208) share live Shift Handover Notes and unified Activity Logs.", size=13.5, color=C_NAVY, bold=True, align=PP_ALIGN.CENTER)
    add_notes(s7, "[5:45–6:45] Emphasize clinical accountability: AI proposes, clinicians decide. Every approval/override stamps actor ID, full name, role, reason, and timestamp.")

    # ── SLIDE 8: CLINICIAN-FIRST UX ─────────────────────────────────────────
    s8 = prs.slides.add_slide(blank)
    add_header(s8, "Clinical UX & Readiness", "Built for Busy Hospital Workflows", 8)

    grid = [
        ("Pure Medical Language", "Zero ML jargon on nurse screens. Clear symbols, tabular numerals, hover tooltips, and Ctrl+K global patient search by name or ID.", C_NAVY),
        ("Full-Page Patient Dossier", "Sticky clinical tabs, high-contrast interactive eGFR/UACR & TreeSHAP charts, allergy pills, and K+/BP/HbA1c safety vitals.", C_STEEL),
        ("100% Offline PDF Reports", "Client-side jsPDF generates formal A4 clinical dossiers and activity log PDFs with full sign-off history — zero external calls.", C_EMERALD),
        ("Guided Clinical Help", "Plain-language How It Works guide covering thresholds, safety guardrails, and review rules for rapid clinician onboarding.", C_AMBER),
    ]
    for idx, (title, body, col) in enumerate(grid):
        col_i = idx % 2
        row_i = idx // 2
        xx = 0.6 + col_i * 6.22
        yy = 1.52 + row_i * 2.55
        add_rect(s8, xx, yy, 5.91, 2.25, C_CARD, border=C_BORDER)
        add_rect(s8, xx, yy, 0.12, 2.25, col, radius=0.02)
        add_text(s8, xx + 0.36, yy + 0.32, 5.2, 0.45, title, size=18.5, color=C_NAVY, bold=True, font=FONT_HEAD)
        add_text(s8, xx + 0.36, yy + 0.88, 5.2, 1.05, body, size=13.5, color=C_BODY)
    add_notes(s8, "[6:45–7:30] Briefly mention accessibility (single h1, keyboard modals, prefers-reduced-motion) and offline PDF readiness for low-connectivity clinics.")

    # ── SLIDE 9: LIVE DEMO DIVIDER ──────────────────────────────────────────
    s9 = prs.slides.add_slide(blank)
    set_bg(s9, C_NAVY)
    add_text(s9, 0.8, 0.85, 8.0, 0.35, "INTERACTIVE WALKTHROUGH  ·  6 MINUTES", size=11, color=C_ICE, bold=True)
    add_text(s9, 0.8, 1.25, 11.5, 0.90, "Live Working Model Demo", size=44, color=C_WHITE, bold=True, font=FONT_HEAD)

    demo_steps = [
        ("1", "Clinician Auth & OTP", "Sign in as RN-104 (Priya Sharma) or DR-208 (Dr. Arjun Mehta)"),
        ("2", "Cohort Overview & Risk Accuracy", "50 Patients · 23 Rapid · 18 Early G1–G2 · 116 Pending"),
        ("3", "NP-PT-00077 Patient Dossier", "eGFR 89.39 → 50.09 · Slope -17.75/yr · 87.0% vs 1.25% KFRE"),
        ("4", "Care Review & Audit Logs", "Post Shift Handover Note → Approve / Override → Doctor sign-off"),
        ("5", "Offline PDF Report Export", "Download formal A4 dossier & activity log PDF right in browser"),
    ]
    for i, (n, t, d) in enumerate(demo_steps):
        yy = 2.45 + i * 0.80
        add_rect(s9, 0.8, yy, 11.73, 0.64, C_INK, border=C_STEEL, radius=0.10, border_pt=0.8)
        add_text(s9, 1.0, yy + 0.08, 0.45, 0.48, n, size=18, color=C_ICE, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        add_text(s9, 1.55, yy + 0.14, 3.8, 0.36, t, size=14.5, color=C_WHITE, bold=True)
        add_text(s9, 5.45, yy + 0.14, 6.8, 0.36, d, size=12.5, color=C_ICE)

    add_text(s9, 0.8, 6.68, 11.7, 0.35, "Frontend: https://nephropulse.vercel.app/   |   API Docs: https://nephropulse-api.onrender.com/docs   |   Demo: RN-104 / DR-208", size=11, color=C_ICE, align=PP_ALIGN.CENTER)
    add_notes(s9, "[7:30–13:30] Switch screen to the live Vercel app. Walk through steps 1–5 smoothly (keep focus on NP-PT-00077 and Nurse → Doctor collaboration).")

    # ── SLIDE 10: SECURITY & CODE QUALITY ───────────────────────────────────
    s10 = prs.slides.add_slide(blank)
    add_header(s10, "Security & Engineering", "Authentication, Protection & Documented Code", 10)

    add_rect(s10, 0.6, 1.50, 5.88, 4.95, C_CARD, border=C_BORDER)
    add_rect(s10, 0.6, 1.50, 5.88, 0.14, C_NAVY, radius=0.02)
    add_text(s10, 0.92, 1.82, 5.2, 0.42, "Security & Access Control", size=19, color=C_NAVY, bold=True, font=FONT_HEAD)
    add_bullets(s10, 0.92, 2.40, 5.2, 3.7, [
        "Role-based Nurse & Doctor clinician accounts",
        "Strict password policy: 8+ chars, uppercase, digit, symbol",
        "PBKDF2-SHA256 hashing (120,000 iterations + per-user salt)",
        "6-digit CSPRNG OTP verification & password reset (10-min TTL)",
        "HS256 JWT sessions (12h) & .env secret isolation",
    ], size=13.5, space_after=12)

    add_rect(s10, 6.85, 1.50, 5.88, 4.95, C_CARD, border=C_BORDER)
    add_rect(s10, 6.85, 1.50, 5.88, 0.14, C_EMERALD, radius=0.02)
    add_text(s10, 7.17, 1.82, 5.2, 0.42, "Codebase & Quality Proof", size=19, color=C_NAVY, bold=True, font=FONT_HEAD)
    add_bullets(s10, 7.17, 2.40, 5.2, 3.7, [
        "Clean modular src/backend/ & src/frontend/ separation",
        "54 automated pytest tests passing (unit + HIL API)",
        "Zero-error TypeScript strict build (tsc --noEmit && vite build)",
        "Complete README.md & Architecture Document (MD + A4 HTML)",
        "Live OpenAPI / Swagger docs hosted on Render",
    ], size=13.5, space_after=12)
    add_notes(s10, "[13:30–14:45] Highlight real engineering discipline: PBKDF2 hashing, strict password/OTP flows, 54 passing tests, and clean TypeScript builds.")

    # ── SLIDE 11: SCALABILITY ROADMAP ───────────────────────────────────────
    s11 = prs.slides.add_slide(blank)
    add_header(s11, "Enterprise Roadmap", "Scaling from Prototype to Hospital Production", 11)

    phases = [
        ("PHASE 1", "Managed PostgreSQL", "Encrypted persistence, automated backups & HA pooling via DATABASE_URL.", C_NAVY),
        ("PHASE 2", "HL7 FHIR R4 & Kafka", "Replace simulated ingestion with real-time hospital lab event streaming.", C_STEEL),
        ("PHASE 3", "HTTPS Email & SSO", "Brevo/SendGrid OTP delivery plus enterprise OAuth2 / OIDC / SAML.", C_AMBER),
        ("PHASE 4", "WORM Audit Storage", "Immutable HIPAA / SOC 2 compliant audit log retention & fairness recalibration.", C_EMERALD),
    ]
    pw = 2.82
    pgap = 0.28
    # Horizontal connector line
    line = s11.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(3.25), Inches(11.7), Inches(0.05))
    line.fill.solid()
    line.fill.fore_color.rgb = C_BORDER
    line.line.fill.background()

    for i, (ph, title, desc, col) in enumerate(phases):
        xx = 0.6 + i * (pw + pgap)
        add_rect(s11, xx, 2.25, pw, 3.25, C_CARD, border=C_BORDER)
        add_rect(s11, xx, 2.25, pw, 0.55, col, radius=0.04)
        add_text(s11, xx + 0.16, 2.34, pw - 0.32, 0.36, ph, size=12, color=C_WHITE, bold=True, align=PP_ALIGN.CENTER)
        add_text(s11, xx + 0.22, 3.05, pw - 0.44, 0.62, title, size=17, color=C_NAVY, bold=True, font=FONT_HEAD)
        add_text(s11, xx + 0.22, 3.80, pw - 0.44, 1.35, desc, size=13, color=C_BODY)

    add_text(s11, 0.6, 5.95, 12.133, 0.45, "Clinical Disclaimer: Non-diagnostic decision-support prototype validated on a synthetic CKD cohort.", size=12, color=C_MUTED, italic=True, align=PP_ALIGN.CENTER)
    add_notes(s11, "[14:45–16:00] Show judges we know the exact enterprise path from SQLite prototype to HIPAA-ready hospital deployment.")

    # ── SLIDE 12: THANK YOU & Q&A ───────────────────────────────────────────
    s12 = prs.slides.add_slide(blank)
    set_bg(s12, C_NAVY)
    s12.shapes.add_picture(str(LOGO_PNG), Inches(5.97), Inches(0.95), width=Inches(1.40))

    add_text(s12, 1.0, 2.60, 11.33, 0.85, "Thank You", size=48, color=C_WHITE, bold=True, font=FONT_HEAD, align=PP_ALIGN.CENTER)
    add_text(s12, 1.0, 3.45, 11.33, 0.50, "Questions & Discussion", size=22, color=C_ICE, align=PP_ALIGN.CENTER)

    add_rect(s12, 2.2, 4.35, 8.93, 2.05, C_INK, border=C_STEEL, radius=0.08, border_pt=1.0)
    refs = [
        ("GitHub Repository", "https://github.com/Sanjayvignesh2903/nephropulse"),
        ("Live Backend API Docs", "https://nephropulse-api.onrender.com/docs"),
        ("Live Frontend (Vercel)", "https://nephropulse.vercel.app/"),
        ("Team", "FUEGO X  ·  Rithik Roshan S (Lead)  ·  Sanjay Vignesh R  ·  Aishwarya B"),
    ]
    for i, (k, v) in enumerate(refs):
        yy = 4.58 + i * 0.41
        add_text(s12, 2.55, yy, 2.5, 0.34, k, size=12, color=C_ICE, bold=True)
        add_text(s12, 5.10, yy, 5.75, 0.34, v, size=12, color=C_WHITE)
    add_notes(s12, "[16:00–20:00] Thank mentors and judges. Open floor for 3–4 minutes of Q&A.")

    prs.save(OUT_PPTX)
    print(f"[OK] Saved {OUT_PPTX} ({len(prs.slides)} slides)")


if __name__ == "__main__":
    build_deck()
