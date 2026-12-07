"""
Phase 3: Exploratory Data Analysis & Consulting-Grade Visualizations.
"""

import json
import os
from pathlib import Path
os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Healthcare consulting color palette
NAVY = "#1B365D"
TEAL = "#008080"
LIGHT_TEAL = "#4DB6AC"
RED_ACCENT = "#C0392B"
SLATE = "#64748B"
LIGHT_GREY = "#E5E7EB"
BG_WHITE = "#FFFFFF"


def set_consulting_style():
    plt.rcParams.update({
        "figure.facecolor": BG_WHITE,
        "axes.facecolor": BG_WHITE,
        "axes.edgecolor": LIGHT_GREY,
        "axes.linewidth": 0.8,
        "axes.grid": True,
        "grid.color": LIGHT_GREY,
        "grid.linestyle": "--",
        "grid.linewidth": 0.6,
        "font.family": "sans-serif",
        "font.size": 10,
        "axes.titlesize": 13,
        "axes.titleweight": "bold",
        "axes.labelsize": 10.5,
        "xtick.labelsize": 9.5,
        "ytick.labelsize": 9.5,
    })


def run_exploratory_analysis(project_root: Path | None = None) -> dict:
    """Generate EDA summary metrics and 6 high-resolution PNG charts."""
    if project_root is None:
        project_root = Path(__file__).resolve().parent.parent

    cleaned_path = project_root / "data" / "processed" / "cleaned_diabetic_data.csv"
    dq_path = project_root / "outputs" / "data_quality_report.csv"
    visuals_dir = project_root / "visuals"
    outputs_dir = project_root / "outputs"
    visuals_dir.mkdir(parents=True, exist_ok=True)
    outputs_dir.mkdir(parents=True, exist_ok=True)

    set_consulting_style()
    df = pd.read_csv(cleaned_path, keep_default_na=False, na_values=[""], low_memory=False)
    dq_df = pd.read_csv(dq_path)
    n_total = len(df)
    n_patients = int(df["patient_nbr"].nunique())
    overall_rate = 100.0 * df["readmitted_30d"].mean()

    # 1. Readmission Distribution
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
    order_3cat = ["NO", ">30", "<30"]
    counts_3cat = df["readmitted"].value_counts().reindex(order_3cat)
    colors_3cat = [SLATE, TEAL, RED_ACCENT]
    bars = axes[0].bar(
        ["No Recorded\nReadmission", "Readmitted\n>30 Days", "Readmitted\n<30 Days"],
        counts_3cat.values,
        color=colors_3cat,
        width=0.58,
    )
    axes[0].set_title(f"3-Category Readmission Outcomes (n = {n_total:,})")
    axes[0].set_ylabel("Hospital Encounters")
    axes[0].set_ylim(0, counts_3cat.max() * 1.18)
    for bar, val in zip(bars, counts_3cat.values):
        pct = 100.0 * val / n_total
        axes[0].text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 800,
            f"{val:,}\n({pct:.1f}%)",
            ha="center", va="bottom", fontsize=9.5, fontweight="bold", color=NAVY,
        )

    bin_counts = df["readmitted_30d"].value_counts().reindex([0, 1])
    bars2 = axes[1].bar(
        ["Not Readmitted <30d\n(NO or >30d)", "Readmitted <30d\n(Target = 1)"],
        bin_counts.values,
        color=[NAVY, RED_ACCENT],
        width=0.52,
    )
    axes[1].set_title(f"Binary 30-Day Readmission Target ({overall_rate:.2f}% Positive)")
    axes[1].set_ylabel("Hospital Encounters")
    axes[1].set_ylim(0, bin_counts.max() * 1.18)
    for bar, val in zip(bars2, bin_counts.values):
        pct = 100.0 * val / n_total
        axes[1].text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 1200,
            f"{val:,}\n({pct:.2f}%)",
            ha="center", va="bottom", fontsize=9.5, fontweight="bold", color=NAVY,
        )
    plt.tight_layout()
    fig.savefig(visuals_dir / "readmission_distribution.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    # 2. Age Group Analysis
    age_order = [
        "[0-10)", "[10-20)", "[20-30)", "[30-40)", "[40-50)",
        "[50-60)", "[60-70)", "[70-80)", "[80-90)", "[90-100)",
    ]
    age_stats = (
        df.groupby("age_group", observed=False)["readmitted_30d"]
        .agg(["count", "mean"])
        .reindex(age_order)
    )
    age_stats["rate_pct"] = age_stats["mean"] * 100.0

    fig, ax1 = plt.subplots(figsize=(11, 5.2))
    x = np.arange(len(age_order))
    ax1.bar(x, age_stats["count"], color=LIGHT_GREY, edgecolor=SLATE, width=0.6, label="Encounter Count")
    ax1.set_ylabel("Hospital Encounters", color=NAVY)
    ax1.set_xticks(x)
    ax1.set_xticklabels(age_order)
    ax1.set_xlabel("Patient Age Bracket (Years)")

    ax2 = ax1.twinx()
    ax2.grid(False)
    ax2.plot(
        x, age_stats["rate_pct"], color=RED_ACCENT, marker="o", linewidth=2.5,
        markersize=7, label="30-Day Readmission Rate (%)",
    )
    ax2.axhline(overall_rate, color=TEAL, linestyle="--", linewidth=1.4, label=f"Overall Mean ({overall_rate:.2f}%)")
    ax2.set_ylabel("30-Day Readmission Rate (%)", color=RED_ACCENT)
    ax2.set_ylim(0, max(age_stats["rate_pct"]) * 1.3)
    for xi, rate in zip(x, age_stats["rate_pct"]):
        ax2.text(xi, rate + 0.45, f"{rate:.1f}%", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color=RED_ACCENT)

    ax1.set_title(f"Encounter Volume and 30-Day Readmission Rate by Age Group (n = {n_total:,})")
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left", frameon=True)
    plt.tight_layout()
    fig.savefig(visuals_dir / "age_group_analysis.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    # 3. Healthcare Utilization (Prior Inpatient, Prior Emergency, LOS)
    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.8))
    util_specs = [
        ("prior_inpatient_cat", ["0", "1", "2+"], "Prior Inpatient Visits (1 Yr)"),
        ("prior_emergency_cat", ["0", "1", "2+"], "Prior Emergency Visits (1 Yr)"),
        ("los_category", ["1-2 days", "3-5 days", "6-9 days", "10+ days"], "Length of Stay"),
    ]
    for ax, (col, order, xlabel) in zip(axes, util_specs):
        grp = df.groupby(col)["readmitted_30d"].agg(["count", "mean"]).reindex(order)
        grp["rate_pct"] = grp["mean"] * 100.0
        bar_colors = [RED_ACCENT if r > overall_rate + 2 else TEAL for r in grp["rate_pct"]]
        bars = ax.bar(order, grp["rate_pct"], color=bar_colors, width=0.55)
        ax.axhline(overall_rate, color=NAVY, linestyle="--", linewidth=1.2, label=f"Mean ({overall_rate:.2f}%)")
        ax.set_title(xlabel)
        ax.set_ylabel("30-Day Readmission Rate (%)")
        ax.set_ylim(0, max(grp["rate_pct"]) * 1.25)
        for bar, (_, row) in zip(bars, grp.iterrows()):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height() + 0.4,
                f"{row['rate_pct']:.1f}%\n(n={int(row['count']):,})",
                ha="center", va="bottom", fontsize=8.5, color=NAVY, fontweight="bold",
            )
        ax.legend(loc="upper left", fontsize=8.5)
    fig.suptitle(f"30-Day Readmission Rate by Healthcare Utilization & Length of Stay (n = {n_total:,})", fontsize=13, fontweight="bold", y=1.03)
    plt.tight_layout()
    fig.savefig(visuals_dir / "healthcare_utilization.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    # 4. Medication & HbA1c Analysis
    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.8))
    med_specs = [
        ("insulin_status", ["No", "Steady", "Up", "Down"], "Insulin Regimen Status"),
        ("med_change_label", ["No", "Yes"], "Diabetes Medication Changed"),
        ("hba1c_status", ["None", "Norm", ">7", ">8"], "HbA1c Test Result"),
    ]
    for ax, (col, order, title) in zip(axes, med_specs):
        grp = df.groupby(col)["readmitted_30d"].agg(["count", "mean"]).reindex(order)
        grp["rate_pct"] = grp["mean"] * 100.0
        bar_colors = [RED_ACCENT if r > overall_rate + 1.5 else NAVY for r in grp["rate_pct"]]
        bars = ax.bar(order, grp["rate_pct"], color=bar_colors, width=0.55)
        ax.axhline(overall_rate, color=TEAL, linestyle="--", linewidth=1.2, label=f"Mean ({overall_rate:.2f}%)")
        ax.set_title(title)
        ax.set_ylabel("30-Day Readmission Rate (%)")
        ax.set_ylim(0, max(grp["rate_pct"]) * 1.28)
        for bar, (_, row) in zip(bars, grp.iterrows()):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height() + 0.3,
                f"{row['rate_pct']:.1f}%\n(n={int(row['count']):,})",
                ha="center", va="bottom", fontsize=8.5, color=NAVY, fontweight="bold",
            )
        ax.legend(loc="upper right", fontsize=8.5)
    fig.suptitle(f"30-Day Readmission Rate by Medication & Lab Monitoring Patterns (n = {n_total:,})", fontsize=13, fontweight="bold", y=1.03)
    plt.tight_layout()
    fig.savefig(visuals_dir / "medication_analysis.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    # 5. LOS & Number of Diagnoses Distribution
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
    los_0 = df.loc[df["readmitted_30d"] == 0, "los_days"]
    los_1 = df.loc[df["readmitted_30d"] == 1, "los_days"]
    axes[0].hist(
        [los_0, los_1], bins=np.arange(0.5, 15.5, 1), density=True,
        color=[NAVY, RED_ACCENT], alpha=0.8, label=["Not Readmitted <30d", "Readmitted <30d"]
    )
    axes[0].set_title("Length of Stay Distribution by 30-Day Readmission")
    axes[0].set_xlabel("Length of Stay (Days)")
    axes[0].set_ylabel("Proportion of Encounters")
    axes[0].legend()

    diag_grp = df.groupby("number_diagnoses")["readmitted_30d"].agg(["count", "mean"])
    diag_grp = diag_grp[diag_grp["count"] >= 50]
    axes[1].plot(diag_grp.index, diag_grp["mean"] * 100.0, marker="o", color=TEAL, linewidth=2.2)
    axes[1].axhline(overall_rate, color=NAVY, linestyle="--", linewidth=1.2, label=f"Mean ({overall_rate:.2f}%)")
    axes[1].set_title("30-Day Readmission Rate by Number of Diagnoses (n >= 50)")
    axes[1].set_xlabel("Number of Recorded Diagnoses")
    axes[1].set_ylabel("30-Day Readmission Rate (%)")
    axes[1].legend()
    plt.tight_layout()
    fig.savefig(visuals_dir / "los_and_diagnoses_distribution.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    # 6. Missing Data & Numerical Correlation
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.2))
    miss_top = dq_df[dq_df["missing_pct"] > 0].sort_values("missing_pct", ascending=True)
    axes[0].barh(miss_top["column_name"], miss_top["missing_pct"], color=NAVY)
    axes[0].set_title("Raw Dataset Missingness (% Missing / '?')")
    axes[0].set_xlabel("Missing Percentage (%)")
    for idx, val in enumerate(miss_top["missing_pct"]):
        axes[0].text(val + 1.0, idx, f"{val:.2f}%", va="center", fontsize=8.5, color=NAVY)
    axes[0].set_xlim(0, 112)

    num_cols = [
        "los_days", "num_lab_procedures", "num_procedures",
        "num_medications", "number_outpatient", "number_emergency",
        "number_inpatient", "number_diagnoses", "readmitted_30d",
    ]
    corr = df[num_cols].corr()
    sns.heatmap(
        corr, annot=True, fmt=".2f", cmap="RdBu_r", center=0,
        ax=axes[1], cbar_kws={"shrink": 0.8}, annot_kws={"size": 7.5},
    )
    axes[1].set_title("Numerical Feature Correlation Matrix")
    plt.tight_layout()
    fig.savefig(visuals_dir / "missing_data_and_correlation.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    eda_summary = {
        "total_encounters": n_total,
        "unique_patients": n_patients,
        "readmitted_30d_count": int(df["readmitted_30d"].sum()),
        "readmitted_30d_rate_pct": round(overall_rate, 2),
        "mean_los_days": round(float(df["los_days"].mean()), 2),
        "median_los_days": round(float(df["los_days"].median()), 2),
        "mean_num_medications": round(float(df["num_medications"].mean()), 2),
        "mean_num_diagnoses": round(float(df["number_diagnoses"].mean()), 2),
        "mean_prior_utilization": round(float(df["total_prior_utilization"].mean()), 2),
    }
    (outputs_dir / "eda_summary.json").write_text(
        json.dumps(eda_summary, indent=2), encoding="utf-8"
    )
    print("EDA complete: 6 high-resolution charts saved to visuals/.")
    return eda_summary


if __name__ == "__main__":
    run_exploratory_analysis()
