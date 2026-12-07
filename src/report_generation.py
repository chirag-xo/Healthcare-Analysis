"""
Phase 6 & 7: Dashboard Extracts, Dashboard Preview, Tableau Setup Guide,
Executive PDFs, Excel Workbook, and 5-Slide PowerPoint Presentation.
"""

import json
import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import numpy as np
import pandas as pd
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.chart import BarChart, Reference
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as RLImage, PageBreak
)

from src.exploratory_analysis import NAVY, TEAL, RED_ACCENT, SLATE, LIGHT_GREY


def generate_tableau_extracts(df: pd.DataFrame, dashboard_dir: Path) -> None:
    """Create Tableau-ready encounter and cohort CSV extracts."""
    tableau_df = pd.DataFrame({
        "Encounter_ID": df["encounter_id"],
        "Patient_ID": df["patient_nbr"],
        "Age_Group": df["age_group"],
        "Age_Cohort": df["age_cohort"],
        "Gender": df["gender"],
        "Race": df["race"],
        "Admission_Type": df["admission_type_group"],
        "Discharge_Disposition": df["discharge_disposition_group"],
        "Admission_Source": df["admission_source_group"],
        "Length_of_Stay_Days": df["los_days"],
        "LOS_Category": df["los_category"],
        "Prior_Inpatient_Visits": df["number_inpatient"],
        "Prior_Emergency_Visits": df["number_emergency"],
        "Prior_Outpatient_Visits": df["number_outpatient"],
        "Total_Prior_Utilization": df["total_prior_utilization"],
        "Prior_Inpatient_Category": df["prior_inpatient_cat"],
        "Num_Medications": df["num_medications"],
        "Num_Diagnoses": df["number_diagnoses"],
        "Primary_Diagnosis_Category": df["primary_diag_cat"],
        "Insulin_Status": df["insulin_status"],
        "Medication_Changed": df["med_change_label"],
        "HbA1c_Status": df["hba1c_status"],
        "Readmitted_Category": df["readmitted"],
        "Readmitted_30d_Flag": df["readmitted_30d"],
        "Encounter_Count": 1,
    })
    tableau_df.to_csv(dashboard_dir / "tableau_data.csv", index=False)

    cohort_summary = (
        df.groupby([
            "age_cohort", "gender", "prior_inpatient_cat",
            "insulin_status", "discharge_disposition_group",
        ], as_index=False)
        .agg(
            Encounter_Count=("encounter_id", "count"),
            Unique_Patients=("patient_nbr", "nunique"),
            Readmissions_30d=("readmitted_30d", "sum"),
            Avg_LOS_Days=("los_days", "mean"),
            Avg_Prior_Utilization=("total_prior_utilization", "mean"),
        )
    )
    cohort_summary["Readmission_Rate_30d_Pct"] = (
        100.0 * cohort_summary["Readmissions_30d"] / cohort_summary["Encounter_Count"]
    ).round(2)
    cohort_summary["Avg_LOS_Days"] = cohort_summary["Avg_LOS_Days"].round(2)
    cohort_summary["Avg_Prior_Utilization"] = cohort_summary["Avg_Prior_Utilization"].round(2)
    cohort_summary = cohort_summary.rename(columns={
        "age_cohort": "Age_Cohort",
        "gender": "Gender",
        "prior_inpatient_cat": "Prior_Inpatient_Category",
        "insulin_status": "Insulin_Status",
        "discharge_disposition_group": "Discharge_Disposition",
    })
    cohort_summary.to_csv(dashboard_dir / "cohort_summary.csv", index=False)


def generate_dashboard_preview(
    df: pd.DataFrame, or_df: pd.DataFrame, model_metrics: dict, dashboard_dir: Path
) -> None:
    """Create an executive 4-section healthcare dashboard preview PNG."""
    fig = plt.figure(figsize=(15, 10.5), facecolor="#F8FAFC")
    gs = gridspec.GridSpec(4, 2, height_ratios=[0.55, 0.75, 1.85, 1.85], hspace=0.42, wspace=0.22)

    # Header banner
    ax_hdr = fig.add_subplot(gs[0, :])
    ax_hdr.set_facecolor(NAVY)
    ax_hdr.set_xticks([])
    ax_hdr.set_yticks([])
    for spine in ax_hdr.spines.values():
        spine.set_visible(False)
    ax_hdr.text(
        0.02, 0.62, "Diabetes Patient Outcomes & 30-Day Readmission Dashboard",
        color="white", fontsize=17, fontweight="bold", va="center",
    )
    ax_hdr.text(
        0.02, 0.22,
        "Real-World Evidence Analysis | 130 US Hospitals (1999-2008) | Analytical Cohort: 99,343 Encounters",
        color="#CBD5E1", fontsize=10.5, va="center",
    )

    # Section A: KPI Cards
    ax_kpi = fig.add_subplot(gs[1, :])
    ax_kpi.set_facecolor("#F8FAFC")
    ax_kpi.axis("off")
    kpis = [
        ("Analytical Encounters", f"{len(df):,}", "Excl. 2,423 expired/hospice", NAVY),
        ("Unique Patients", f"{df['patient_nbr'].nunique():,}", "1.42 encounters/patient", TEAL),
        ("30-Day Readmission Rate", f"{100.0 * df['readmitted_30d'].mean():.2f}%", f"{int(df['readmitted_30d'].sum()):,} encounters <30d", RED_ACCENT),
        ("Avg Length of Stay", f"{df['los_days'].mean():.2f} days", f"Median: {df['los_days'].median():.0f} days", NAVY),
        ("Avg Prior Utilization", f"{df['total_prior_utilization'].mean():.2f} visits", "Inpatient + ED + Outpatient", TEAL),
    ]
    card_w = 0.185
    for i, (title, val, sub, accent) in enumerate(kpis):
        x0 = 0.01 + i * 0.198
        rect = plt.Rectangle((x0, 0.05), card_w, 0.88, facecolor="white", edgecolor="#CBD5E1", linewidth=1.1, transform=ax_kpi.transAxes)
        ax_kpi.add_patch(rect)
        top_bar = plt.Rectangle((x0, 0.86), card_w, 0.07, facecolor=accent, transform=ax_kpi.transAxes)
        ax_kpi.add_patch(top_bar)
        ax_kpi.text(x0 + 0.012, 0.68, title, fontsize=9, color=SLATE, fontweight="bold", transform=ax_kpi.transAxes)
        ax_kpi.text(x0 + 0.012, 0.38, val, fontsize=15.5, color=accent, fontweight="bold", transform=ax_kpi.transAxes)
        ax_kpi.text(x0 + 0.012, 0.15, sub, fontsize=8, color=SLATE, transform=ax_kpi.transAxes)

    # Section B1: Readmission by Age Group
    ax_b1 = fig.add_subplot(gs[2, 0])
    age_order = ["[0-10)", "[10-20)", "[20-30)", "[30-40)", "[40-50)", "[50-60)", "[60-70)", "[70-80)", "[80-90)", "[90-100)"]
    age_grp = df.groupby("age_group")["readmitted_30d"].mean().reindex(age_order) * 100.0
    bars = ax_b1.bar(range(len(age_order)), age_grp.values, color=TEAL, width=0.6)
    ax_b1.axhline(100.0 * df["readmitted_30d"].mean(), color=RED_ACCENT, linestyle="--", linewidth=1.2)
    ax_b1.set_xticks(range(len(age_order)))
    ax_b1.set_xticklabels([a.strip("[]()") for a in age_order], fontsize=8, rotation=25)
    ax_b1.set_ylabel("30-Day Readmission (%)")
    ax_b1.set_title("Section B: 30-Day Readmission Rate by Age Group", fontsize=11, fontweight="bold", color=NAVY)
    ax_b1.set_ylim(0, max(age_grp.values) * 1.22)
    for b, v in zip(bars, age_grp.values):
        ax_b1.text(b.get_x() + b.get_width()/2, v + 0.3, f"{v:.1f}%", ha="center", fontsize=7.5, color=NAVY)

    # Section B2: Outcome Donut
    ax_b2 = fig.add_subplot(gs[2, 1])
    counts_3 = df["readmitted"].value_counts().reindex(["NO", ">30", "<30"])
    wedges, texts, autotexts = ax_b2.pie(
        counts_3.values,
        labels=["No Recorded\nReadmission", "Readmitted\n>30 Days", "Readmitted\n<30 Days"],
        autopct="%1.1f%%",
        colors=[LIGHT_GREY, TEAL, RED_ACCENT],
        startangle=90,
        wedgeprops={"width": 0.45, "edgecolor": "white"},
        textprops={"fontsize": 9},
    )
    ax_b2.set_title("Section B: Readmission Outcome Distribution", fontsize=11, fontweight="bold", color=NAVY)

    # Section C: Healthcare Utilization (Prior Inpatient & LOS)
    ax_c = fig.add_subplot(gs[3, 0])
    inp_grp = df.groupby("prior_inpatient_cat")["readmitted_30d"].mean().reindex(["0", "1", "2+"]) * 100.0
    los_grp = df.groupby("los_category")["readmitted_30d"].mean().reindex(["1-2 days", "3-5 days", "6-9 days", "10+ days"]) * 100.0
    labels_c = ["Prior Inp: 0", "Prior Inp: 1", "Prior Inp: 2+", "LOS: 1-2d", "LOS: 3-5d", "LOS: 6-9d", "LOS: 10+d"]
    vals_c = list(inp_grp.values) + list(los_grp.values)
    cols_c = [NAVY, NAVY, RED_ACCENT, TEAL, TEAL, TEAL, RED_ACCENT]
    y_c = np.arange(len(labels_c))
    ax_c.barh(y_c, vals_c, color=cols_c, height=0.6)
    ax_c.set_yticks(y_c)
    ax_c.set_yticklabels(labels_c, fontsize=8.5)
    ax_c.set_xlabel("30-Day Readmission Rate (%)")
    ax_c.set_xlim(0, max(vals_c) * 1.22)
    ax_c.set_title("Section C: Utilization & LOS Readmission Rates", fontsize=11, fontweight="bold", color=NAVY)
    for idx, v in enumerate(vals_c):
        ax_c.text(v + 0.4, idx, f"{v:.1f}%", va="center", fontsize=8, fontweight="bold", color=NAVY)

    # Section D: Top Adjusted Odds Ratios + Model AUC
    ax_d = fig.add_subplot(gs[3, 1])
    top_ors = or_df.sort_values("adjusted_or", ascending=False).head(6).sort_values("adjusted_or", ascending=True)
    y_d = np.arange(len(top_ors))
    ax_d.axvline(1.0, color=NAVY, linestyle="--", linewidth=1.2)
    ax_d.errorbar(
        top_ors["adjusted_or"], y_d,
        xerr=[top_ors["adjusted_or"] - top_ors["ci_lower_95"], top_ors["ci_upper_95"] - top_ors["adjusted_or"]],
        fmt="o", color=RED_ACCENT, ecolor=RED_ACCENT, elinewidth=2, capsize=4,
    )
    ax_d.set_yticks(y_d)
    ax_d.set_yticklabels(top_ors["predictor"], fontsize=8.5)
    ax_d.set_xlabel("Adjusted Odds Ratio (95% CI)")
    rf_auc = [m["roc_auc"] for m in model_metrics["models"] if "Random Forest" in m["model"]][0]
    lr_auc = [m["roc_auc"] for m in model_metrics["models"] if "Logistic" in m["model"]][0]
    ax_d.set_title(f"Section D: Top Risk Factors (RF AUC={rf_auc:.3f}, LR AUC={lr_auc:.3f})", fontsize=11, fontweight="bold", color=NAVY)

    fig.savefig(dashboard_dir / "dashboard_preview.png", dpi=250, bbox_inches="tight")
    plt.close(fig)


def generate_tableau_guide(dashboard_dir: Path) -> None:
    """Write detailed Tableau setup guide without fabricating .twb/.twbx files."""
    guide = """# Tableau Interactive Dashboard Setup Guide

> **Note:** No Tableau workbook (`.twb`/`.twbx`) was fabricated because Tableau Desktop is not installed in this execution environment. Use the prepared datasets (`tableau_data.csv` and `cohort_summary.csv`) and the step-by-step instructions below to build the interactive dashboard in Tableau Desktop or Tableau Public in ~15 minutes.

## 1. Data Connection
1. Open **Tableau Desktop** or **Tableau Public**.
2. Connect to **Text File** and select `dashboard/tableau_data.csv` (99,343 rows).
3. Verify data types:
   - `Encounter_ID`, `Patient_ID`: String or Whole Number (Dimension)
   - `Readmitted_30d_Flag`, `Encounter_Count`, `Length_of_Stay_Days`, `Prior_Inpatient_Visits`: Whole Number (Measure)

## 2. Required Calculated Fields
Create these calculated fields via **Analysis > Create Calculated Field**:
- **30-Day Readmission Rate**:
  ```tableau
  SUM([Readmitted_30d_Flag]) / SUM([Encounter_Count])
  ```
  *(Format as Percentage with 2 decimal places)*
- **Unique Patients**:
  ```tableau
  COUNTD([Patient_ID])
  ```
- **Elevated Risk Flag**:
  ```tableau
  IF [30-Day Readmission Rate] > 0.15 THEN "Elevated Risk (>15%)" ELSE "Standard Risk" END
  ```

## 3. Color Palette
- **Primary Navy:** `#1B365D`
- **Primary Teal:** `#008080`
- **Elevated Risk Red:** `#C0392B`
- **Neutral Grey:** `#E5E7EB`

## 4. Worksheets to Build
1. **KPI Banner (`KPI_Summary`)**: Place `SUM(Encounter_Count)`, `Unique Patients`, `30-Day Readmission Rate`, `AVG(Length_of_Stay_Days)`, and `AVG(Total_Prior_Utilization)` on Text.
2. **Age Group Readmission (`Age_Analysis`)**: Columns: `Age_Group` | Rows: `30-Day Readmission Rate` (Bar, Teal `#008080`). Add reference line at Average (`11.39%`).
3. **Outcome Breakdown (`Outcome_Donut`)**: Marks: Pie | Color: `Readmitted_Category` | Angle: `SUM(Encounter_Count)`.
4. **Utilization Risk (`Utilization_Bar`)**: Columns: `30-Day Readmission Rate` | Rows: `Prior_Inpatient_Category`, `LOS_Category` | Color: `Elevated Risk Flag`.
5. **Cohort Table (`High_Risk_Cohorts`)**: Connect `dashboard/cohort_summary.csv` as a second data source. Rows: `Age_Cohort`, `Prior_Inpatient_Category`, `Discharge_Disposition`, `Insulin_Status` | Text: `Encounter_Count`, `Readmission_Rate_30d_Pct` | Filter: `Encounter_Count >= 200`.

## 5. Dashboard Assembly & Publishing
- Set Dashboard Size to **Fixed Size: 1400 x 900 px**.
- Arrange in a 4-section grid matching `dashboard/dashboard_preview.png`.
- Add global filters applied to all worksheets using `tableau_data.csv`: `Age_Cohort`, `Gender`, `Insulin_Status`, `Admission_Type`.
- Publish via **Server > Tableau Public > Save to Tableau Public**.
"""
    (dashboard_dir / "tableau_setup_guide.md").write_text(guide, encoding="utf-8")


def build_pdf_reports(
    reports_dir: Path, visuals_dir: Path, eda: dict, stat_df: pd.DataFrame,
    or_df: pd.DataFrame, model_metrics: dict
) -> None:
    """Generate executive_summary.pdf (2-3 pages) and key_findings.pdf."""
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("TitleNavy", parent=styles["Title"], textColor=colors.HexColor(NAVY), fontSize=18, spaceAfter=8)
    h1_style = ParagraphStyle("H1Navy", parent=styles["Heading1"], textColor=colors.HexColor(NAVY), fontSize=13, spaceBefore=10, spaceAfter=4)
    body_style = ParagraphStyle("Body", parent=styles["BodyText"], fontSize=9.5, leading=13, spaceAfter=5)

    # A. Executive Summary PDF
    exec_doc = SimpleDocTemplate(str(reports_dir / "executive_summary.pdf"), pagesize=letter, topMargin=0.6*inch, bottomMargin=0.6*inch)
    story = [
        Paragraph("Real-World Evidence: Diabetes Patient Outcomes & Hospital Readmission Analysis", title_style),
        Paragraph("<b>Executive Summary Report</b> | Retrospective Observational Cohort Study (1999–2008)", body_style),
        Spacer(1, 6),
        Paragraph("1. Business Context & Research Objective", h1_style),
        Paragraph(
            "Unplanned 30-day hospital readmissions represent a major clinical quality challenge and financial burden for health systems. "
            "This study analyzes retrospective real-world hospital encounter data across 130 US hospitals to identify patient demographics, "
            "prior healthcare utilization, length of stay, and medication patterns associated with 30-day readmission among patients with diabetes. "
            "All analyses distinguish statistical association and predictive risk stratification from causal inference.",
            body_style,
        ),
        Paragraph("2. Dataset Overview & Cohort Construction", h1_style),
        Paragraph(
            f"From 101,766 raw encounters (71,518 unique patients) in the UCI Diabetes 130-US Hospitals dataset, we excluded 2,423 encounters "
            f"resulting in death or hospice transfer (discharge disposition IDs 11, 13, 14, 19, 20, 21) where 30-day readmission is not observable. "
            f"The final analytical cohort comprises <b>{eda['total_encounters']:,} encounters</b> across <b>{eda['unique_patients']:,} unique patients</b>. "
            f"Overall, <b>{eda['readmitted_30d_count']:,} encounters ({eda['readmitted_30d_rate_pct']}%)</b> resulted in a recorded readmission within 30 days.",
            body_style,
        ),
        Paragraph("3. Analytical Methodology", h1_style),
        Paragraph(
            "• <b>SQL Cohort Segmentation:</b> Relational SQLite database (patients, encounters, and 3 CMS lookup tables) executing 10 analytical queries.<br/>"
            "• <b>Statistical Testing:</b> Chi-square and Mann-Whitney U tests with Holm-Bonferroni correction, plus a patient-level index-encounter sensitivity analysis.<br/>"
            "• <b>Multivariable Modelling:</b> Logistic regression with patient-clustered standard errors to estimate adjusted odds ratios (ORs).<br/>"
            "• <b>Predictive Modelling:</b> Leakage-free, patient-grouped 80:20 train/test split (0 overlapping patients) comparing Dummy, Logistic Regression, and Random Forest models.",
            body_style,
        ),
        Paragraph("4. Key Analytical Findings", h1_style),
        Paragraph(
            "• <b>Prior Inpatient Utilization:</b> Strongest predictor of 30-day readmission. Encounters with 2+ prior inpatient visits had a <b>22.02%</b> readmission rate vs. <b>8.59%</b> for 0 prior visits (adjusted OR = 1.31 per additional visit, p &lt; 0.001).<br/>"
            "• <b>Discharge Destination:</b> Transfers to short-term hospitals (OR = 1.83), post-acute/SNF/rehab facilities (OR = 1.71), and leaving AMA (OR = 1.44) carried significantly higher adjusted odds than routine home discharge.<br/>"
            "• <b>Insulin &amp; Medication Confounding:</b> Unadjusted readmission rates were higher when insulin was adjusted (Down: 14.22%, Up: 13.33% vs. No insulin: 10.21%). Notably, general medication change was significant unadjusted (p = 5.14e-09) but became non-significant after multivariable adjustment (OR = 0.95, p = 0.055), illustrating confounding by clinical complexity.<br/>"
            "• <b>Predictive Performance:</b> Random Forest achieved ROC-AUC = <b>0.6651</b> (PR-AUC = 0.2121 vs. 0.1119 baseline) and Recall = <b>60.51%</b>, demonstrating moderate discriminative signal from administrative/EHR discharge features.",
            body_style,
        ),
        Paragraph("5. Business Implications &amp; Next Steps", h1_style),
        Paragraph(
            "Healthcare organizations can use these findings to prioritize transitional care investigations—such as post-discharge follow-up calls, "
            "medication reconciliation for patients with insulin titration, and SNF/rehab handoff protocols—specifically targeting cohorts with 2+ prior "
            "inpatient admissions. Prospective validation on contemporary EHR data is required before any clinical deployment.",
            body_style,
        ),
        Paragraph("6. Study Limitations", h1_style),
        Paragraph(
            "This retrospective observational study uses historical 1999–2008 data, lacks key clinical biomarkers (e.g., eGFR, social determinants, exact outpatient adherence), "
            "captures readmissions only within the 130-hospital network ('NO' does not confirm absence of external readmission), and exhibits moderate predictive AUC (~0.665). "
            "It is an educational real-world data analysis, not a clinically validated decision tool.",
            body_style,
        ),
    ]
    exec_doc.build(story)

    # B. Key Findings PDF
    kf_doc = SimpleDocTemplate(str(reports_dir / "key_findings.pdf"), pagesize=letter, topMargin=0.5*inch, bottomMargin=0.5*inch)
    kf_story = [
        Paragraph("Key Analytical Findings &amp; Statistical Evidence", title_style),
        Paragraph("<b>Diabetes 130-US Hospitals Real-World Evidence Study</b>", body_style),
        Spacer(1, 6),
        Paragraph("1. Hypothesis Testing Summary (All Encounters vs. Patient-Level Sensitivity)", h1_style),
    ]
    stat_rows = [["Hypothesis", "Scope", "Statistic", "Holm p-value", "Effect Size"]]
    for _, r in stat_df.iterrows():
        scope_short = "All (n=99,343)" if "99,343" in r["cohort_scope"] else "Index (n=69,990)"
        stat_rows.append([
            r["hypothesis"].replace(" vs 30-Day Readmission", ""),
            scope_short,
            f"{r['test_statistic']:,.1f}",
            f"{r['p_value_holm']:.2e}",
            f"{r['effect_size']:.4f}",
        ])
    t_stat = Table(stat_rows, colWidths=[2.3*inch, 1.3*inch, 0.9*inch, 1.0*inch, 0.9*inch])
    t_stat.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(NAVY)),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F1F5F9")]),
    ]))
    kf_story.extend([t_stat, Spacer(1, 10)])

    kf_story.append(Paragraph("2. Predictive Model Comparison (Patient-Grouped Test Set, n = 19,802)", h1_style))
    mod_rows = [["Model", "ROC-AUC", "PR-AUC", "Recall", "Specificity", "Precision", "Accuracy"]]
    for m in model_metrics["models"]:
        mod_rows.append([
            m["model"], f"{m['roc_auc']:.4f}", f"{m['pr_auc']:.4f}",
            f"{m['recall']:.4f}", f"{m['specificity']:.4f}", f"{m['precision']:.4f}", f"{m['accuracy']:.4f}"
        ])
    t_mod = Table(mod_rows, colWidths=[2.1*inch, 0.75*inch, 0.75*inch, 0.7*inch, 0.8*inch, 0.75*inch, 0.75*inch])
    t_mod.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(TEAL)),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
    ]))
    kf_story.extend([t_mod, PageBreak()])

    kf_story.append(Paragraph("3. Key Visualizations", h1_style))
    for img_name, caption in [
        ("healthcare_utilization.png", "Figure 1: 30-Day Readmission Rate by Prior Utilization & Length of Stay"),
        ("odds_ratio_forest_plot.png", "Figure 2: Multivariable Adjusted Odds Ratios (Patient-Clustered 95% CI)"),
        ("roc_curve.png", "Figure 3: ROC Curve Comparison on Patient-Grouped Test Set"),
    ]:
        img_path = visuals_dir / img_name
        if img_path.exists():
            kf_story.append(Paragraph(caption, body_style))
            kf_story.append(RLImage(str(img_path), width=6.4*inch, height=3.2*inch))
            kf_story.append(Spacer(1, 8))

    kf_doc.build(kf_story)


def build_excel_workbook(
    reports_dir: Path, df: pd.DataFrame, dq_df: pd.DataFrame,
    stat_df: pd.DataFrame, or_df: pd.DataFrame, model_metrics: dict
) -> None:
    """Create professionally formatted multi-tab Excel workbook."""
    wb = openpyxl.Workbook()
    header_fill = PatternFill("solid", fgColor="1B365D")
    header_font = Font(color="FFFFFF", bold=True, size=10)
    thin_border = Border(
        left=Side(style="thin", color="CBD5E1"),
        right=Side(style="thin", color="CBD5E1"),
        top=Side(style="thin", color="CBD5E1"),
        bottom=Side(style="thin", color="CBD5E1"),
    )

    def style_sheet(ws, df_sheet, pct_cols=None):
        pct_cols = pct_cols or []
        ws.append(list(df_sheet.columns))
        for cell in ws[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center")
        for row in df_sheet.itertuples(index=False):
            ws.append(list(row))
        for r_idx in range(2, ws.max_row + 1):
            for c_idx in range(1, ws.max_column + 1):
                c = ws.cell(row=r_idx, column=c_idx)
                c.border = thin_border
                if ws.cell(row=1, column=c_idx).value in pct_cols and isinstance(c.value, (int, float)):
                    c.number_format = "0.00%"
        ws.auto_filter.ref = ws.dimensions
        for col in ws.columns:
            max_len = max(len(str(cell.value or "")) for cell in col)
            ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 42)

    # Tab 1: Executive Summary
    ws1 = wb.active
    ws1.title = "Executive Summary"
    exec_df = pd.DataFrame([
        {"Metric": "Raw Dataset Encounters", "Value": 101766},
        {"Metric": "Excluded (Expired / Hospice)", "Value": 2423},
        {"Metric": "Final Analytical Encounters", "Value": len(df)},
        {"Metric": "Unique Patients", "Value": int(df["patient_nbr"].nunique())},
        {"Metric": "30-Day Readmissions", "Value": int(df["readmitted_30d"].sum())},
        {"Metric": "30-Day Readmission Rate", "Value": round(float(df["readmitted_30d"].mean()), 4)},
        {"Metric": "Mean Length of Stay (days)", "Value": round(float(df["los_days"].mean()), 2)},
        {"Metric": "Mean Prior Utilization (visits)", "Value": round(float(df["total_prior_utilization"].mean()), 2)},
    ])
    style_sheet(ws1, exec_df)
    ws1["B7"].number_format = "0.00%"

    # Tab 2: Data Quality
    ws2 = wb.create_sheet("Data Quality")
    style_sheet(ws2, dq_df)

    # Tab 3: Patient Demographics
    ws3 = wb.create_sheet("Patient Demographics")
    demo_df = df.groupby(["age_cohort", "gender"], as_index=False).agg(
        Encounters=("encounter_id", "count"),
        Unique_Patients=("patient_nbr", "nunique"),
        Readmissions_30d=("readmitted_30d", "sum"),
    )
    demo_df["Readmission_Rate"] = demo_df["Readmissions_30d"] / demo_df["Encounters"]
    style_sheet(ws3, demo_df, pct_cols=["Readmission_Rate"])

    # Tab 4: Readmission Analysis (with Bar Chart)
    ws4 = wb.create_sheet("Readmission Analysis")
    ins_df = df.groupby("insulin_status", as_index=False).agg(
        Encounters=("encounter_id", "count"),
        Readmissions_30d=("readmitted_30d", "sum"),
    )
    ins_df["Readmission_Rate"] = ins_df["Readmissions_30d"] / ins_df["Encounters"]
    style_sheet(ws4, ins_df, pct_cols=["Readmission_Rate"])
    chart = BarChart()
    chart.title = "30-Day Readmission Rate by Insulin Status"
    data_ref = Reference(ws4, min_col=4, min_row=1, max_row=ws4.max_row)
    cats_ref = Reference(ws4, min_col=1, min_row=2, max_row=ws4.max_row)
    chart.add_data(data_ref, titles_from_data=True)
    chart.set_categories(cats_ref)
    ws4.add_chart(chart, "F2")

    # Tab 5: Healthcare Utilization
    ws5 = wb.create_sheet("Healthcare Utilization")
    util_df = df.groupby(["prior_inpatient_cat", "los_category"], as_index=False).agg(
        Encounters=("encounter_id", "count"),
        Readmissions_30d=("readmitted_30d", "sum"),
    )
    util_df["Readmission_Rate"] = util_df["Readmissions_30d"] / util_df["Encounters"]
    style_sheet(ws5, util_df, pct_cols=["Readmission_Rate"])
    ws5.conditional_formatting.add(
        f"E2:E{ws5.max_row}",
        ColorScaleRule(start_type="min", start_color="FFFFFF", end_type="max", end_color="F87171"),
    )

    # Tab 6: Statistical Results
    ws6 = wb.create_sheet("Statistical Results")
    style_sheet(ws6, stat_df[["hypothesis", "cohort_scope", "test_name", "sample_size", "test_statistic", "p_value_holm", "effect_size_name", "effect_size", "significant_at_0_05"]])

    # Tab 7: Model Comparison
    ws7 = wb.create_sheet("Model Comparison")
    style_sheet(ws7, pd.DataFrame(model_metrics["models"]))

    # Tab 8: Data Dictionary
    ws8 = wb.create_sheet("Data Dictionary")
    dd_rows = pd.DataFrame([
        {"Variable": "readmitted_30d", "Type": "Binary (0/1)", "Description": "1 if readmitted <30 days; 0 if >30 days or no recorded readmission"},
        {"Variable": "los_days", "Type": "Integer", "Description": "Hospital length of stay (1-14 days)"},
        {"Variable": "number_inpatient", "Type": "Integer", "Description": "Prior inpatient visits in preceding year"},
        {"Variable": "insulin_status", "Type": "Categorical", "Description": "Insulin regimen status (No, Steady, Up, Down)"},
        {"Variable": "med_change", "Type": "Binary (0/1)", "Description": "1 if diabetes medication was changed during encounter"},
        {"Variable": "hba1c_measured", "Type": "Binary (0/1)", "Description": "1 if HbA1c lab test was performed"},
    ])
    style_sheet(ws8, dd_rows)

    wb.save(reports_dir / "healthcare_analysis.xlsx")


def build_pptx_deck(
    reports_dir: Path, visuals_dir: Path, eda: dict, model_metrics: dict
) -> None:
    """Create 5-slide consulting PowerPoint presentation (no ZS branding)."""
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    navy_rgb = RGBColor(0x1B, 0x36, 0x5D)
    teal_rgb = RGBColor(0x00, 0x80, 0x80)
    dark_rgb = RGBColor(0x1E, 0x29, 0x3B)

    def add_header(slide, title_text: str, subtitle_text: str):
        tb = slide.shapes.add_textbox(Inches(0.6), Inches(0.35), Inches(12.1), Inches(0.95))
        tf = tb.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = title_text
        p.font.size = Pt(24)
        p.font.bold = True
        p.font.color.rgb = navy_rgb
        p2 = tf.add_paragraph()
        p2.text = subtitle_text
        p2.font.size = Pt(12.5)
        p2.font.color.rgb = teal_rgb

    def add_bullets(slide, left, top, width, height, items):
        tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
        tf = tb.text_frame
        tf.word_wrap = True
        for i, item in enumerate(items):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.text = f"• {item}"
            p.font.size = Pt(14)
            p.font.color.rgb = dark_rgb
            p.space_after = Pt(10)

    # Slide 1: Business Problem & Objective
    s1 = prs.slides.add_slide(blank_layout)
    add_header(
        s1,
        "Diabetes 30-Day Readmissions Affect 11.39% of Analytical Encounters",
        "Real-World Evidence (RWE) Study | Business Problem & Analytical Objective",
    )
    add_bullets(s1, 0.7, 1.7, 11.8, 4.8, [
        "Business Challenge: Unplanned 30-day hospital readmissions drive avoidable morbidity and healthcare resource strain.",
        f"Study Scope: {eda['total_encounters']:,} inpatient diabetes encounters ({eda['unique_patients']:,} unique patients) across 130 US hospitals (1999–2008).",
        "Core Objective: Identify demographic, utilization, and treatment factors associated with 30-day readmission at discharge.",
        "Methodological Rigor: Explicitly separates statistical association, predictive risk stratification, and causal inference.",
        "Deliverables: SQLite cohort analytics, patient-clustered logistic regression, leakage-free ML models, and Tableau-ready extracts.",
    ])

    # Slide 2: Dataset & Methodology
    s2 = prs.slides.add_slide(blank_layout)
    add_header(
        s2,
        "Rigorous Cohort Cleaning & Patient-Grouped Validation Prevent Data Leakage",
        "Real-World Dataset & End-to-End Analytical Methodology",
    )
    add_bullets(s2, 0.7, 1.6, 5.8, 5.2, [
        "Raw Data: 101,766 encounters (50 columns); 0 duplicate encounter IDs.",
        "Clinical Exclusion: Removed 2,423 expired/hospice discharges (unobservable readmission).",
        "Missingness Handling: Dropped weight (96.86% missing); preserved 'None' in HbA1c/glucose.",
        "Statistical Rigor: Holm-Bonferroni correction + patient-clustered standard errors.",
        "Leakage-Free ML: 80:20 GroupShuffleSplit by patient_nbr (0 overlapping patients).",
    ])
    s2.shapes.add_picture(str(visuals_dir / "readmission_distribution.png"), Inches(6.7), Inches(1.6), width=Inches(6.0))

    # Slide 3: Key Patient Cohort Findings
    s3 = prs.slides.add_slide(blank_layout)
    add_header(
        s3,
        "Prior Inpatient Utilization & Discharge Destination Dominate Readmission Risk",
        "Key Patient Cohort & Healthcare Utilization Findings",
    )
    s3.shapes.add_picture(str(visuals_dir / "healthcare_utilization.png"), Inches(0.6), Inches(1.5), width=Inches(12.1))
    add_bullets(s3, 0.7, 5.7, 12.0, 1.5, [
        "2+ prior inpatient visits = 22.02% readmission rate vs. 8.59% for 0 prior visits (2.56x higher observed risk).",
        "Insulin adjustments (Down: 14.22%, Up: 13.33%) correlate with higher readmission than no insulin (10.21%).",
    ])

    # Slide 4: Statistical Risk Factors & Model Performance
    s4 = prs.slides.add_slide(blank_layout)
    add_header(
        s4,
        "Multivariable Regression Isolates Independent Risk Factors; RF Reaches 0.665 AUC",
        "Adjusted Odds Ratios & Predictive Model Performance",
    )
    s4.shapes.add_picture(str(visuals_dir / "odds_ratio_forest_plot.png"), Inches(0.5), Inches(1.45), width=Inches(6.3))
    s4.shapes.add_picture(str(visuals_dir / "roc_curve.png"), Inches(7.0), Inches(1.55), width=Inches(5.8))
    rf_m = [m for m in model_metrics["models"] if "Random Forest" in m["model"]][0]
    add_bullets(s4, 7.0, 5.6, 5.8, 1.5, [
        f"Random Forest: ROC-AUC = {rf_m['roc_auc']:.3f}, PR-AUC = {rf_m['pr_auc']:.3f}, Recall = {rf_m['recall']*100:.1f}%.",
        "General med_change loses significance after adjustment (p = 0.055), revealing confounding.",
    ])

    # Slide 5: Recommendations & Limitations
    s5 = prs.slides.add_slide(blank_layout)
    add_header(
        s5,
        "Prioritize Transitional Care Investigations for High-Utilization & SNF Cohorts",
        "Healthcare Recommendations & Study Limitations",
    )
    add_bullets(s5, 0.7, 1.6, 5.9, 5.2, [
        "Recommendation 1: Target post-discharge follow-up studies on patients with 2+ prior inpatient visits.",
        "Recommendation 2: Evaluate structured SNF/rehab & short-term hospital handoff protocols (OR = 1.71–1.83).",
        "Recommendation 3: Prioritize pharmacist-led medication reconciliation for patients undergoing insulin titration.",
        "Validation Needed: Prospective pilot testing required to assess causal impact on readmissions.",
    ])
    add_bullets(s5, 6.9, 1.6, 5.8, 5.2, [
        "Limitation 1: Historical 1999–2008 observational data; modern diabetes therapies & care pathways differ.",
        "Limitation 2: Unmeasured confounding (eGFR, social determinants, outpatient adherence).",
        "Limitation 3: Network-bounded outcome ('NO' does not confirm absence of external readmission).",
        "Limitation 4: Moderate AUC (0.665) — suitable for risk stratification research, not clinical deployment.",
    ])

    prs.save(reports_dir / "executive_presentation.pptx")


def run_report_generation(project_root: Path | None = None) -> dict:
    """Execute Phase 6 and Phase 7 deliverable generation."""
    if project_root is None:
        project_root = Path(__file__).resolve().parent.parent

    cleaned_path = project_root / "data" / "processed" / "cleaned_diabetic_data.csv"
    outputs_dir = project_root / "outputs"
    visuals_dir = project_root / "visuals"
    dashboard_dir = project_root / "dashboard"
    reports_dir = project_root / "reports"
    dashboard_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(cleaned_path, keep_default_na=False, na_values=[""], low_memory=False)
    dq_df = pd.read_csv(outputs_dir / "data_quality_report.csv")
    stat_df = pd.read_csv(outputs_dir / "statistical_results.csv")
    or_df = pd.read_csv(outputs_dir / "odds_ratios.csv")
    eda = json.loads((outputs_dir / "eda_summary.json").read_text(encoding="utf-8"))
    model_metrics = json.loads((outputs_dir / "model_metrics.json").read_text(encoding="utf-8"))

    generate_tableau_extracts(df, dashboard_dir)
    generate_dashboard_preview(df, or_df, model_metrics, dashboard_dir)
    generate_tableau_guide(dashboard_dir)
    build_pdf_reports(reports_dir, visuals_dir, eda, stat_df, or_df, model_metrics)
    build_excel_workbook(reports_dir, df, dq_df, stat_df, or_df, model_metrics)
    build_pptx_deck(reports_dir, visuals_dir, eda, model_metrics)

    print("Report generation complete: Tableau CSVs, dashboard preview, 2 PDFs, Excel, and 5-slide PPTX saved.")
    return {"status": "success"}


if __name__ == "__main__":
    run_report_generation()
