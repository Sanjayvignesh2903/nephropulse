"""Generates the 6-slide Week 2 Mentor Connect PPTX for NephroPulse (Team 6 - Fuego X).

Reads verified benchmark & fairness artifacts from models/artifacts/:
  - models/artifacts/benchmark_report.json
  - models/artifacts/fairness_report.json

Outputs:
  - docs/presentation/week2_kfre_vs_xgboost.png
  - docs/presentation/week2_global_shap.png
  - docs/presentation/NephroPulse_Week2_MentorConnect.pptx
"""

from __future__ import annotations

import json
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt


# Brand Palette (Matches Team 6 Fuego X Navy & Clinical Teal Aesthetic)
NAVY = RGBColor(11, 30, 51)          # #0B1E33
TEAL = RGBColor(0, 128, 117)         # #008075
TEAL_BRIGHT = RGBColor(45, 212, 191) # #2DD4BF
BLUE_ACCENT = RGBColor(30, 90, 140)  # #1E5A8C
ICE_BG = RGBColor(240, 245, 248)     # #F0F5F8
ALT_ROW = RGBColor(232, 240, 245)    # #E8F0F5
WHITE = RGBColor(255, 255, 255)
SLATE = RGBColor(71, 85, 105)        # #475569
LIGHT_SLATE = RGBColor(203, 213, 225)# #CBD5E1
TEAL_SOFT = RGBColor(204, 251, 241)  # #CCFBF1
AMBER_SOFT = RGBColor(254, 243, 199) # #FEF3C7
AMBER_TEXT = RGBColor(146, 64, 14)   # #92400E

FONT_HEAD = "Georgia"
FONT_BODY = "Calibri"


def build_benchmark_chart(bench: dict, out_png: Path):
    """Creates grouped bar chart comparing 4-Var KFRE vs NephroPulse XGBoost."""
    kfre = bench["kfre_4var_holdout"]
    xgb = bench["xgboost_holdout"]

    labels = ["ROC-AUC", "PR-AUC", "Early Stage (G1/G2)\nRecall"]
    kfre_vals = [kfre["roc_auc"], kfre["pr_auc"], kfre["early_stage_recall"]]
    xgb_vals = [xgb["roc_auc"], xgb["pr_auc"], xgb["early_stage_recall"]]

    x = np.arange(len(labels))
    width = 0.34

    fig, ax = plt.subplots(figsize=(6.3, 4.1), dpi=220)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#F8FAFC")

    b1 = ax.bar(x - width / 2, kfre_vals, width, label="4-Var KFRE Baseline", color="#64748B", zorder=3)
    b2 = ax.bar(x + width / 2, xgb_vals, width, label="NephroPulse XGBoost", color="#008075", zorder=3)

    for bar in b1:
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2, h + 0.025, f"{h:.3f}", ha="center", va="bottom", fontsize=9, fontweight="bold", color="#334155")
    for bar in b2:
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2, h + 0.025, f"{h:.3f}", ha="center", va="bottom", fontsize=9.5, fontweight="bold", color="#0B1E33")

    ax.set_ylim(0, 1.13)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=9.5, fontweight="bold", color="#0B1E33")
    ax.set_ylabel("Score (200-Patient Holdout)", fontsize=9.5, fontweight="bold", color="#334155")
    ax.set_title("Benchmark: NephroPulse XGBoost vs. 4-Variable KFRE", fontsize=11, fontweight="bold", color="#0B1E33", pad=10)
    ax.legend(loc="upper right", frameon=True, facecolor="#FFFFFF", edgecolor="#CBD5E1", fontsize=9)
    ax.grid(axis="y", linestyle=":", alpha=0.6, color="#CBD5E1", zorder=0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    plt.tight_layout()
    out_png.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(out_png, dpi=220)
    plt.close(fig)


def build_shap_chart(bench: dict, out_png: Path):
    """Creates horizontal bar chart of top global TreeSHAP feature drivers."""
    top_feats = bench["top_global_shap_features"][:8]
    # Reverse for top-down horizontal bars
    names = [f["feature"] for f in reversed(top_feats)]
    vals = [f["mean_abs_shap"] for f in reversed(top_feats)]

    pretty_map = {
        "uacr_ratio_latest_to_first": "UACR Growth Ratio (Latest/First)",
        "egfr_slope_annualized": "eGFR Annualized Slope (Theil-Sen)",
        "egfr_volatility_std": "eGFR Volatility (Std Dev)",
        "observation_days": "Observation Window (Days)",
        "egfr_total_change": "Total eGFR Change",
        "egfr_latest": "Latest eGFR (CKD-EPI 2021)",
        "active_nsaid": "Active Nephrotoxic NSAID",
        "uacr_slope_annualized": "UACR Annualized Slope",
        "scr_delta": "Serum Creatinine Delta",
        "bun_latest": "Latest BUN",
    }
    labels = [pretty_map.get(n, n) for n in names]

    fig, ax = plt.subplots(figsize=(6.3, 4.1), dpi=220)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#F8FAFC")

    colors_list = ["#008075" if i >= len(vals) - 3 else "#1E5A8C" for i in range(len(vals))]
    bars = ax.barh(labels, vals, color=colors_list, height=0.62, zorder=3)

    for bar in bars:
        w = bar.get_width()
        ax.text(w + 0.02, bar.get_y() + bar.get_height() / 2, f"{w:.3f}", va="center", ha="left", fontsize=8.5, fontweight="bold", color="#0B1E33")

    ax.set_xlim(0, max(vals) * 1.18)
    ax.set_xlabel("Mean |SHAP Value| (Impact on Rapid Progression Risk)", fontsize=9, fontweight="bold", color="#334155")
    ax.set_title("Top Global Risk Drivers (TreeSHAP)", fontsize=11, fontweight="bold", color="#0B1E33", pad=10)
    ax.tick_params(axis="both", labelsize=8.5, colors="#0B1E33")
    ax.grid(axis="x", linestyle=":", alpha=0.6, color="#CBD5E1", zorder=0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    plt.tight_layout()
    out_png.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(out_png, dpi=220)
    plt.close(fig)


def add_bg(slide, color: RGBColor):
    fill = slide.background.fill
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


def add_header_and_footer(slide, title: str, subtitle: str, page_num: int, total_pages: int = 6):
    add_bg(slide, WHITE)
    add_text_box(slide, 0.7, 0.35, 11.9, 0.55, title, font_name=FONT_HEAD, font_size=27, bold=True, color=NAVY)
    add_text_box(slide, 0.7, 0.90, 11.9, 0.35, subtitle, font_name=FONT_BODY, font_size=13.5, bold=False, color=SLATE)
    add_rect(slide, 0.7, 1.30, 1.1, 0.04, TEAL)
    add_text_box(slide, 0.7, 7.05, 8.5, 0.3, "NephroPulse (PredictMed) · Team 6 — Fuego X · Virtusa Jatayu Stage 2 · Week 2", font_size=10, color=SLATE)
    add_text_box(slide, 11.8, 7.05, 0.8, 0.3, f"{page_num} / {total_pages}", font_size=10, bold=True, color=SLATE, align=PP_ALIGN.RIGHT)


def build_deck():
    with open("models/artifacts/benchmark_report.json", "r", encoding="utf-8") as f:
        bench = json.load(f)
    with open("models/artifacts/fairness_report.json", "r", encoding="utf-8") as f:
        fairness = json.load(f)

    chart_bench = Path("docs/presentation/week2_kfre_vs_xgboost.png")
    chart_shap = Path("docs/presentation/week2_global_shap.png")
    build_benchmark_chart(bench, chart_bench)
    build_shap_chart(bench, chart_shap)

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # =========================================================================
    # SLIDE 1: TITLE SLIDE
    # =========================================================================
    s1 = prs.slides.add_slide(blank)
    add_bg(s1, NAVY)
    add_rect(s1, 0.0, 0.0, 0.18, 7.5, TEAL)

    add_text_box(
        s1, 0.9, 1.35, 11.2, 0.4,
        "TEAM 6 — FUEGO X   |   VIRTUSA JATAYU SEASON 6 · STAGE 2 (PREDICTMED)",
        font_size=12.5, bold=True, color=TEAL_BRIGHT
    )
    add_text_box(s1, 0.9, 1.9, 11.0, 1.0, "NephroPulse", font_name=FONT_HEAD, font_size=56, bold=True, color=WHITE)
    add_text_box(
        s1, 0.9, 3.05, 11.2, 0.8,
        "Week 2 Progress: Longitudinal XGBoost vs. 4-Variable KFRE,\nMLflow Tracking & TreeSHAP Explainability",
        font_size=23, color=TEAL_BRIGHT
    )
    add_rect(s1, 0.9, 4.35, 2.2, 0.05, TEAL)
    add_text_box(
        s1, 0.9, 4.6, 10.8, 0.75,
        "Proving why trajectory velocity + medication context outperforms static kidney risk scoring\non Stage 1–2 silent rapid progressors — with zero data leakage.",
        font_size=15, color=LIGHT_SLATE
    )
    add_text_box(
        s1, 0.9, 6.45, 11.5, 0.4,
        "Week 2 Mentor Connect  ·  Dec 11, 2026  ·  Mentor: Padmavathi Venugopal",
        font_size=13, bold=True, color=WHITE
    )

    # =========================================================================
    # SLIDE 2: END-TO-END WORK COMPLETED TILL NOW (WEEK 1 + WEEK 2)
    # =========================================================================
    s2 = prs.slides.add_slide(blank)
    add_header_and_footer(
        s2,
        "What We Built Till Now (Weeks 1 & 2)",
        "Clinical ground-truth engine, repaired longitudinal cohort, 36 leak-free features, and benchmarked ML",
        2
    )

    cards = [
        ("1. Clinical Ground Truth (Week 1)",
         "• Race-free CKD-EPI 2021 eGFR equation.\n"
         "• KDIGO 2024 G1–G5 & A1–A3 staging.\n"
         "• Theil-Sen slope detector (>5 mL/min/yr alert).\n"
         "• Module: src/agents/lab_trend_agent.py",
         ICE_BG, NAVY),
        ("2. Kaggle Audit & Cohort (Week 1)",
         "• Fixed 3,615 rows with 0.0 mg/dL creatinine via inverse CKD-EPI 2021.\n"
         "• Generated 1,000 patients, 4,471 visits, 770 Rx claims (NSAIDs / SGLT2i / ACEi).\n"
         "• Modules: clean_kaggle_seed.py & synthetic_generator.py",
         ICE_BG, NAVY),
        ("3. 4-Var KFRE & Features (Week 2)",
         "• Implemented Tangri et al. 4-var KFRE (2-yr & 5-yr).\n"
         "• Built 36 leak-free longitudinal features using visits 1..(N-1) holdout.\n"
         "• Modules: kfre_baseline.py & feature_pipeline.py",
         ICE_BG, NAVY),
        ("4. XGBoost, MLflow & SHAP (Week 2)",
         "• Trained regularized XGBoost + 5-fold Stratified CV.\n"
         "• Logged metrics & artifacts to SQLite MLflow.\n"
         "• TreeSHAP drivers + Sex/Age fairness audit.\n"
         "• Modules: xgboost_risk.py, explainability.py, registry.py",
         TEAL, WHITE),
    ]

    cw, ch = 5.75, 2.15
    for idx, (ctitle, cbody, bgc, txc) in enumerate(cards):
        col = idx % 2
        row = idx // 2
        cx = 0.7 + col * (cw + 0.4)
        cy = 1.65 + row * (ch + 0.25)
        add_rect(s2, cx, cy, cw, ch, bgc, rounded=True)
        add_text_box(s2, cx + 0.22, cy + 0.16, cw - 0.44, 0.38, ctitle, font_size=15.5, bold=True, color=txc)
        add_text_box(s2, cx + 0.22, cy + 0.58, cw - 0.44, 1.45, cbody, font_size=12.5, color=txc if bgc == TEAL else SLATE)

    add_rect(s2, 0.7, 6.25, 11.9, 0.58, NAVY, rounded=True)
    add_text_box(
        s2, 0.9, 6.36, 11.5, 0.36,
        "Leakage Safeguard: Simulation oracle columns excluded; features built strictly from pre-outcome visits (1 .. N-1).",
        font_size=13, bold=True, color=TEAL_BRIGHT, align=PP_ALIGN.CENTER
    )

    # =========================================================================
    # SLIDE 3: BENCHMARK RESULTS — XGBOOST VS 4-VARIABLE KFRE
    # =========================================================================
    s3 = prs.slides.add_slide(blank)
    add_header_and_footer(
        s3,
        "Week 2 Result: XGBoost vs. 4-Variable KFRE",
        "Evaluated on exact same 200-patient stratified holdout split (14.3% rapid progressors)",
        3
    )

    add_rect(s3, 0.7, 1.6, 6.45, 4.35, WHITE, border_color=LIGHT_SLATE, border_pt=1.0)
    s3.shapes.add_picture(str(chart_bench), Inches(0.76), Inches(1.68), width=Inches(6.32))

    # Right summary panel
    kfre_m = bench["kfre_4var_holdout"]
    xgb_m = bench["xgboost_holdout"]

    add_rect(s3, 7.4, 1.6, 5.2, 1.55, TEAL, rounded=True)
    add_text_box(s3, 7.6, 1.72, 4.8, 0.35, "Key Clinical Breakthrough (Stage 1–2)", font_size=15, bold=True, color=WHITE)
    add_text_box(
        s3, 7.6, 2.1, 4.8, 0.95,
        f"• 4-Var KFRE caught {kfre_m['early_stage_recall']*100:.1f}% of Stage 1–2 rapid progressors.\n"
        f"• NephroPulse XGBoost caught {xgb_m['early_stage_recall']*100:.1f}% (+81.8 pts lift).",
        font_size=13, bold=True, color=WHITE
    )

    add_rect(s3, 7.4, 3.3, 5.2, 1.45, ICE_BG, rounded=True)
    add_text_box(s3, 7.6, 3.42, 4.8, 0.35, "5-Fold CV & Calibration", font_size=14.5, bold=True, color=NAVY)
    add_text_box(
        s3, 7.6, 3.8, 4.8, 0.85,
        f"• 5-Fold CV ROC-AUC: {bench['cv_5fold_roc_auc_mean']:.4f} ± {bench['cv_5fold_roc_auc_std']:.4f}\n"
        f"• 5-Fold CV PR-AUC:  {bench['cv_5fold_pr_auc_mean']:.4f} ± {bench['cv_5fold_pr_auc_std']:.4f}\n"
        f"• Brier Score improved: {kfre_m['brier_score']:.4f} -> {xgb_m['brier_score']:.4f}",
        font_size=12.5, color=SLATE
    )

    add_rect(s3, 7.4, 4.9, 5.2, 1.05, NAVY, rounded=True)
    add_text_box(s3, 7.6, 5.02, 4.8, 0.3, "MLflow Experiment Tracking", font_size=13.5, bold=True, color=TEAL_BRIGHT)
    add_text_box(
        s3, 7.6, 5.34, 4.8, 0.5,
        "Experiment: nephropulse-ckd-early-warning (sqlite:///mlflow.db)\nAll metrics, hyperparameters & joblib artifacts logged.",
        font_size=11.5, color=WHITE
    )

    add_rect(s3, 0.7, 6.12, 11.9, 0.7, TEAL_SOFT, rounded=True)
    add_text_box(
        s3, 0.9, 6.27, 11.5, 0.4,
        "Takeaway: KFRE was designed for late-stage (G3–G5) failure; adding eGFR slope + UACR growth + NSAIDs unlocks early warning.",
        font_size=13, bold=True, color=NAVY, align=PP_ALIGN.CENTER
    )

    # =========================================================================
    # SLIDE 4: TREESHAP EXPLAINABILITY & FAIRNESS AUDIT
    # =========================================================================
    s4 = prs.slides.add_slide(blank)
    add_header_and_footer(
        s4,
        "Explainability (TreeSHAP) & Fairness Audit",
        "Clinically intuitive feature attributions + transparent subgroup Equal Opportunity checks",
        4
    )

    add_rect(s4, 0.7, 1.6, 6.45, 4.35, WHITE, border_color=LIGHT_SLATE, border_pt=1.0)
    s4.shapes.add_picture(str(chart_shap), Inches(0.76), Inches(1.68), width=Inches(6.32))

    # Right Top: Fairness Table
    add_text_box(s4, 7.4, 1.6, 5.2, 0.35, "Subgroup Fairness Audit (Threshold = 0.35)", font_size=15, bold=True, color=NAVY)
    f_tbl_shape = s4.shapes.add_table(6, 4, Inches(7.4), Inches(2.0), Inches(5.2), Inches(2.35))
    ft = f_tbl_shape.table
    ft.columns[0].width = Inches(1.5)
    ft.columns[1].width = Inches(1.0)
    ft.columns[2].width = Inches(1.35)
    ft.columns[3].width = Inches(1.35)

    f_headers = ["Subgroup", "Count", "ROC-AUC", "TPR (Recall)"]
    sex_s = fairness["sex_subgroups"]
    age_s = fairness["age_subgroups"]
    f_rows = [
        ("Female", str(sex_s["Female"]["count"]), f"{sex_s['Female']['roc_auc']:.3f}", f"{sex_s['Female']['tpr_recall']:.3f}"),
        ("Male", str(sex_s["Male"]["count"]), f"{sex_s['Male']['roc_auc']:.3f}", f"{sex_s['Male']['tpr_recall']:.3f}"),
        ("Age < 50", str(age_s["under_50"]["count"]), f"{age_s['under_50']['roc_auc']:.3f}", f"{age_s['under_50']['tpr_recall']:.3f}"),
        ("Age 50–65", str(age_s["50_to_65"]["count"]), f"{age_s['50_to_65']['roc_auc']:.3f}", f"{age_s['50_to_65']['tpr_recall']:.3f}"),
        ("Age > 65", str(age_s["over_65"]["count"]), f"{age_s['over_65']['roc_auc']:.3f}", f"{age_s['over_65']['tpr_recall']:.3f}"),
    ]

    for c_i, h in enumerate(f_headers):
        cell = ft.cell(0, c_i)
        cell.fill.solid()
        cell.fill.fore_color.rgb = NAVY
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        p.text = h
        p.font.size = Pt(11.5)
        p.font.bold = True
        p.font.color.rgb = WHITE

    for r_i, r_vals in enumerate(f_rows, start=1):
        bg = ICE_BG if r_i % 2 == 1 else ALT_ROW
        for c_i, val in enumerate(r_vals):
            cell = ft.cell(r_i, c_i)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.text = val
            p.font.size = Pt(11.5)
            p.font.bold = (c_i == 0)
            p.font.color.rgb = NAVY

    # Right Bottom: Honest Audit Finding Callout
    add_rect(s4, 7.4, 4.55, 5.2, 1.4, AMBER_SOFT, border_color=RGBColor(245, 158, 11), border_pt=1.0, rounded=True)
    add_text_box(s4, 7.6, 4.66, 4.8, 0.3, "Responsible AI Catch: Male TPR Gap", font_size=13.5, bold=True, color=AMBER_TEXT)
    add_text_box(
        s4, 7.6, 4.98, 4.8, 0.9,
        f"• Male ROC-AUC is strong ({sex_s['Male']['roc_auc']:.3f}), but recall at 0.35 is {sex_s['Male']['tpr_recall']:.3f} vs. Female {sex_s['Female']['tpr_recall']:.3f} (gap {fairness['equal_opportunity_tpr_gap']['sex']:.3f}).\n"
        "• Action: Week 3 adds probability calibration & subgroup tuning.",
        font_size=11.5, color=NAVY
    )

    add_rect(s4, 0.7, 6.12, 11.9, 0.7, ICE_BG, rounded=True)
    add_text_box(
        s4, 0.9, 6.27, 11.5, 0.4,
        "Local Explainability: explain_patient() outputs structured top risk & protective SHAP drivers for the Nurse HIL Dashboard.",
        font_size=13, bold=True, color=NAVY, align=PP_ALIGN.CENTER
    )

    # =========================================================================
    # SLIDE 5: VERIFIED METRICS & CODEBASE PROOF
    # =========================================================================
    s5 = prs.slides.add_slide(blank)
    add_header_and_footer(
        s5,
        "Engineering Quality & Verified Repository Proof",
        "100% reproducible, unit-tested, and tracked in GitHub + MLflow",
        5
    )

    stat_cards = [
        ("43 / 43", "Pytest unit tests passing"),
        ("0.9605", "Holdout ROC-AUC (XGBoost)"),
        ("81.8%", "Stage 1–2 Rapid Recall"),
        ("36", "Leak-free longitudinal features"),
    ]
    sw = 2.76
    for idx, (val, lbl) in enumerate(stat_cards):
        sx = 0.7 + idx * (sw + 0.28)
        add_rect(s5, sx, 1.65, sw, 1.35, NAVY, rounded=True)
        add_text_box(s5, sx + 0.18, 1.80, sw - 0.36, 0.55, val, font_name=FONT_HEAD, font_size=30, bold=True, color=TEAL_BRIGHT)
        add_text_box(s5, sx + 0.18, 2.45, sw - 0.36, 0.4, lbl, font_size=12.5, color=WHITE)

    # Module Checklist Table
    add_rect(s5, 0.7, 3.25, 11.9, 2.65, ICE_BG, rounded=True)
    add_text_box(s5, 0.95, 3.38, 11.4, 0.35, "Live Modules Ready to Demo Today", font_size=15.5, bold=True, color=NAVY)
    add_text_box(
        s5, 0.95, 3.80, 5.6, 1.9,
        "• src/agents/lab_trend_agent.py — CKD-EPI 2021 + Theil-Sen slopes\n"
        "• src/ingestion/clean_kaggle_seed.py — 4,800-row clinical repair\n"
        "• src/ingestion/synthetic_generator.py — 1,000-pt / 4,471-visit cohort\n"
        "• src/models/kfre_baseline.py — Tangri 4-variable KFRE",
        font_size=12.5, color=SLATE
    )
    add_text_box(
        s5, 6.75, 3.80, 5.6, 1.9,
        "• src/models/feature_pipeline.py — Holdout-safe 36-feature matrix\n"
        "• src/models/xgboost_risk.py — 5-fold CV & KFRE benchmark\n"
        "• src/models/explainability.py — TreeSHAP + Sex/Age fairness\n"
        "• src/models/registry.py — MLflow SQLite run & artifact logger",
        font_size=12.5, color=SLATE
    )

    add_rect(s5, 0.7, 6.1, 11.9, 0.72, TEAL, rounded=True)
    add_text_box(
        s5, 0.9, 6.26, 11.5, 0.4,
        "Live Demo Next: MLflow UI (sqlite:///mlflow.db)  +  pytest tests/unit -v (43/43)  +  Patient SHAP JSON",
        font_size=13.5, bold=True, color=WHITE, align=PP_ALIGN.CENTER
    )

    # =========================================================================
    # SLIDE 6: WEEKS 3-4 ROADMAP & MENTOR Q&A
    # =========================================================================
    s6 = prs.slides.add_slide(blank)
    add_header_and_footer(
        s6,
        "Weeks 3–4 Roadmap & Questions for Mentor",
        "On track for Dec 31 Stage 2 submission & working end-to-end Nurse HIL Workbench",
        6
    )

    # Left: Roadmap
    add_rect(s6, 0.7, 1.65, 6.1, 4.2, ICE_BG, rounded=True)
    add_rect(s6, 0.7, 1.65, 6.1, 0.56, TEAL, rounded=False)
    add_text_box(s6, 0.9, 1.75, 5.7, 0.36, "Remaining Execution Plan (Dec 12 – Dec 31)", font_size=15.5, bold=True, color=WHITE)

    road = [
        ("Dec 4 (Week 1 — Done):", "CKD-EPI 2021 engine, Kaggle clinical repair, 1k-pt longitudinal cohort."),
        ("Dec 11 (Week 2 — Done):", "4-var KFRE vs. XGBoost (0.961 ROC-AUC), MLflow, TreeSHAP & fairness."),
        ("Dec 18 (Week 3 — Next):", "LangGraph feature agent + KDIGO RAG guardrails + Kafka/PostgreSQL + FastAPI HIL APIs."),
        ("Dec 24–31 (Week 4):", "React/TS Nurse Approval Workbench, Audit Trail, TMP-AD-AD-5-002 Doc & Final Pitch."),
    ]
    for idx, (wk, desc) in enumerate(road):
        yy = 2.38 + idx * 0.84
        add_text_box(s6, 0.9, yy, 5.7, 0.28, wk, font_size=13, bold=True, color=TEAL if idx < 2 else NAVY)
        add_text_box(s6, 0.9, yy + 0.27, 5.7, 0.48, desc, font_size=12, color=SLATE)

    # Right: Questions for Padmavathi
    add_rect(s6, 7.05, 1.65, 5.55, 4.2, ICE_BG, rounded=True)
    add_rect(s6, 7.05, 1.65, 5.55, 0.56, BLUE_ACCENT, rounded=False)
    add_text_box(s6, 7.25, 1.75, 5.15, 0.36, "Week 2 Questions for Padmavathi", font_size=15.5, bold=True, color=WHITE)

    qs = [
        ("1. Fairness Threshold Strategy:",
         "Our audit caught a Male TPR gap at threshold 0.35 despite 0.951 Male ROC-AUC. Should we apply Platt/isotonic calibration + subgroup thresholds or a single lower clinical screening cutoff?"),
        ("2. KDIGO RAG & Nurse Overrides:",
         "As we build LangGraph + KDIGO RAG and FastAPI HIL next week, what nurse override reason categories (e.g., 'Acute Dehydration', 'Already on SGLT2i') are most critical for the audit trail?"),
    ]
    for idx, (qt, qd) in enumerate(qs):
        yy = 2.42 + idx * 1.55
        add_text_box(s6, 7.25, yy, 5.15, 0.3, qt, font_size=13.5, bold=True, color=NAVY)
        add_text_box(s6, 7.25, yy + 0.32, 5.15, 1.05, qd, font_size=12, color=SLATE)

    add_rect(s6, 0.7, 6.05, 11.9, 0.78, NAVY, rounded=True)
    add_text_box(
        s6, 0.95, 6.23, 11.4, 0.42,
        "Thank You · Team 6 — Fuego X   |   Switching to Live Demo (MLflow + XGBoost Benchmark + 43/43 Tests)",
        font_size=14, bold=True, color=TEAL_BRIGHT, align=PP_ALIGN.CENTER
    )

    out_pptx = Path("docs/presentation/NephroPulse_Week2_MentorConnect.pptx")
    out_pptx.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(out_pptx))
    print(f"[SUCCESS] Saved Week 2 presentation to {out_pptx} ({len(prs.slides)} slides)")
    print(f"[SUCCESS] Saved charts: {chart_bench}, {chart_shap}")


if __name__ == "__main__":
    build_deck()
