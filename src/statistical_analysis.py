"""
Phase 4: Statistical Hypothesis Testing, Patient-Level Sensitivity Analysis,
and Multivariable Logistic Regression with Patient-Clustered Standard Errors.
"""

from pathlib import Path
import os
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats
import statsmodels.api as sm
from statsmodels.stats.multitest import multipletests

from src.exploratory_analysis import (
    NAVY, TEAL, RED_ACCENT, SLATE, LIGHT_GREY, set_consulting_style
)


def cramers_v(contingency: pd.DataFrame) -> float:
    """Compute bias-corrected Cramér's V for a contingency table."""
    chi2 = stats.chi2_contingency(contingency)[0]
    n = contingency.to_numpy().sum()
    r, k = contingency.shape
    phi2 = chi2 / n
    phi2_corr = max(0.0, phi2 - ((k - 1) * (r - 1)) / (n - 1))
    r_corr = r - ((r - 1) ** 2) / (n - 1)
    k_corr = k - ((k - 1) ** 2) / (n - 1)
    denom = min(k_corr - 1, r_corr - 1)
    return float(np.sqrt(phi2_corr / denom)) if denom > 0 else 0.0


def run_hypothesis_suite(df_sub: pd.DataFrame, scope_label: str) -> list[dict]:
    """Run the 5 predefined hypothesis tests on a given DataFrame."""
    n = len(df_sub)
    results = []

    chi_specs = [
        (
            "H1: Age Group vs 30-Day Readmission",
            "age_group",
            "No association between age group and 30-day readmission.",
            "30-day readmission rate differs across age groups.",
            "Chi-square assumes independent observations; sensitivity check uses 1 encounter/patient.",
        ),
        (
            "H2: Prior Inpatient Visits vs 30-Day Readmission",
            "prior_inpatient_cat",
            "No association between prior inpatient visits (0, 1, 2+) and 30-day readmission.",
            "30-day readmission rate differs by prior inpatient utilization.",
            "Categorized counts (0, 1, 2+); unadjusted for comorbidities.",
        ),
        (
            "H3: Medication Change vs 30-Day Readmission",
            "med_change_label",
            "No association between diabetes medication change and 30-day readmission.",
            "30-day readmission rate differs by medication change status.",
            "Binary exposure; medication change may reflect clinical instability (confounding by indication).",
        ),
        (
            "H4: Insulin Status vs 30-Day Readmission",
            "insulin_status",
            "No association between insulin regimen status (No, Steady, Up, Down) and 30-day readmission.",
            "30-day readmission rate differs across insulin regimen statuses.",
            "Unadjusted association; insulin adjustment often reflects disease severity.",
        ),
    ]

    for label, col, h0, h1, assumption in chi_specs:
        ct = pd.crosstab(df_sub[col], df_sub["readmitted_30d"])
        chi2, p_val, dof, _ = stats.chi2_contingency(ct)
        v = cramers_v(ct)
        results.append({
            "hypothesis": label,
            "cohort_scope": scope_label,
            "test_name": f"Chi-square (df={dof})",
            "sample_size": n,
            "test_statistic": round(float(chi2), 4),
            "p_value": float(p_val),
            "effect_size_name": "Cramer's V",
            "effect_size": round(v, 4),
            "null_hypothesis": h0,
            "alternative_hypothesis": h1,
            "assumptions_limitations": assumption,
        })

    # H5: Length of stay difference
    los_pos = df_sub.loc[df_sub["readmitted_30d"] == 1, "los_days"]
    los_neg = df_sub.loc[df_sub["readmitted_30d"] == 0, "los_days"]
    u_stat, p_u = stats.mannwhitneyu(los_pos, los_neg, alternative="two-sided")
    n1, n0 = len(los_pos), len(los_neg)
    # Rank-biserial correlation: r = 1 - (2U)/(n1*n0) or (2U/(n1*n0) - 1)
    rank_biserial = float((2.0 * u_stat) / (n1 * n0) - 1.0)
    t_stat, p_t = stats.ttest_ind(los_pos, los_neg, equal_var=False)

    results.append({
        "hypothesis": "H5: Length of Stay vs 30-Day Readmission",
        "cohort_scope": scope_label,
        "test_name": "Mann-Whitney U (two-sided)",
        "sample_size": n,
        "test_statistic": round(float(u_stat), 2),
        "p_value": float(p_u),
        "effect_size_name": "Rank-biserial r",
        "effect_size": round(rank_biserial, 4),
        "null_hypothesis": "Distribution of hospital length of stay is identical across 30-day readmission groups.",
        "alternative_hypothesis": "Distribution of hospital length of stay differs between readmitted and non-readmitted encounters.",
        "assumptions_limitations": (
            f"Non-parametric test for skewed LOS; Welch's t-test confirms "
            f"(t={t_stat:.2f}, p={p_t:.2e}; mean {los_pos.mean():.2f} vs {los_neg.mean():.2f} days)."
        ),
    })

    # Apply Holm-Bonferroni correction within this scope
    raw_p = [r["p_value"] for r in results]
    reject, p_holm, _, _ = multipletests(raw_p, alpha=0.05, method="holm")
    for r, rej, ph in zip(results, reject, p_holm):
        r["p_value_holm"] = float(ph)
        r["significant_at_0_05"] = bool(rej)
        r["interpretation"] = (
            f"Statistically significant after Holm correction (p_holm={ph:.2e}); "
            f"{r['effect_size_name']}={r['effect_size']:.4f}."
            if rej
            else f"Not statistically significant after Holm correction (p_holm={ph:.4f})."
        )
    return results


def run_statistical_analysis(project_root: Path | None = None) -> dict:
    """Execute hypothesis tests, patient-level sensitivity, and multivariable logit."""
    if project_root is None:
        project_root = Path(__file__).resolve().parent.parent

    cleaned_path = project_root / "data" / "processed" / "cleaned_diabetic_data.csv"
    outputs_dir = project_root / "outputs"
    visuals_dir = project_root / "visuals"
    outputs_dir.mkdir(parents=True, exist_ok=True)
    visuals_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(cleaned_path, keep_default_na=False, na_values=[""], low_memory=False)

    # 1. Hypothesis tests: Full encounter cohort + Patient-level index encounter sensitivity
    full_results = run_hypothesis_suite(df, "All Analytical Encounters (n=99,343)")
    df_index = df[df["encounter_seq"] == 1].copy()
    sens_results = run_hypothesis_suite(
        df_index, f"Patient-Level Index Encounters (n={len(df_index):,})"
    )
    stat_df = pd.DataFrame(full_results + sens_results)
    stat_df.to_csv(outputs_dir / "statistical_results.csv", index=False)

    # 2. Multivariable Logistic Regression with Patient-Clustered Standard Errors
    reg_df = df[df["gender"].isin(["Female", "Male"])].copy()

    # Build explicit dummy variables with documented reference categories
    # Ref: age_cohort='50-69', gender='Female', race='Caucasian',
    #      insulin_status='No', discharge_disposition_group='Home'
    X_parts = [
        reg_df[[
            "los_days", "number_inpatient", "number_emergency",
            "number_outpatient", "num_medications", "number_diagnoses",
            "med_change", "hba1c_measured",
        ]].astype(float)
    ]

    def make_dummies(series: pd.Series, ref: str, prefix: str) -> pd.DataFrame:
        d = pd.get_dummies(series, prefix=prefix, dtype=float)
        ref_col = f"{prefix}_{ref}"
        if ref_col in d.columns:
            d = d.drop(columns=[ref_col])
        return d

    X_parts.append(make_dummies(reg_df["age_cohort"], "50-69", "age"))
    X_parts.append(make_dummies(reg_df["gender"], "Female", "gender"))
    X_parts.append(make_dummies(reg_df["race"], "Caucasian", "race"))
    X_parts.append(make_dummies(reg_df["insulin_status"], "No", "insulin"))
    X_parts.append(make_dummies(reg_df["discharge_disposition_group"], "Home", "discharge"))

    X = pd.concat(X_parts, axis=1)
    X = sm.add_constant(X, has_constant="add")
    y = reg_df["readmitted_30d"].astype(float)

    logit_model = sm.Logit(y, X)
    logit_res = logit_model.fit(
        cov_type="cluster",
        cov_kwds={"groups": reg_df["patient_nbr"]},
        disp=False,
    )

    or_records = []
    conf_int = logit_res.conf_int()
    for term in logit_res.params.index:
        if term == "const":
            continue
        coef = float(logit_res.params[term])
        se = float(logit_res.bse[term])
        ci_low, ci_high = float(conf_int.loc[term, 0]), float(conf_int.loc[term, 1])
        pval = float(logit_res.pvalues[term])
        or_records.append({
            "predictor": term,
            "coef": round(coef, 4),
            "clustered_se": round(se, 4),
            "adjusted_or": round(float(np.exp(coef)), 4),
            "ci_lower_95": round(float(np.exp(ci_low)), 4),
            "ci_upper_95": round(float(np.exp(ci_high)), 4),
            "p_value": pval,
            "significant_0_05": pval < 0.05,
        })

    or_df = pd.DataFrame(or_records).sort_values("adjusted_or", ascending=True)
    or_df.to_csv(outputs_dir / "odds_ratios.csv", index=False)

    # 3. Forest Plot of Adjusted Odds Ratios
    set_consulting_style()
    label_map = {
        "discharge_Short-Term Hospital": "Discharge: Short-Term Hospital (vs Home)",
        "discharge_Post-Acute/SNF/Rehab": "Discharge: Post-Acute/SNF/Rehab (vs Home)",
        "discharge_Left AMA": "Discharge: Left AMA (vs Home)",
        "discharge_Home Health/IV": "Discharge: Home Health/IV (vs Home)",
        "discharge_Other/Unknown": "Discharge: Other/Unknown (vs Home)",
        "number_inpatient": "Prior Inpatient Visits (per +1 visit)",
        "number_diagnoses": "Number of Diagnoses (per +1 diag)",
        "los_days": "Length of Stay (per +1 day)",
        "number_emergency": "Prior Emergency Visits (per +1 visit)",
        "number_outpatient": "Prior Outpatient Visits (per +1 visit)",
        "num_medications": "Distinct Medications (per +1 med)",
        "med_change": "Diabetes Medication Changed (vs No)",
        "hba1c_measured": "HbA1c Measured (vs Not Measured)",
        "insulin_Down": "Insulin: Decreased (vs No Insulin)",
        "insulin_Up": "Insulin: Increased (vs No Insulin)",
        "insulin_Steady": "Insulin: Steady (vs No Insulin)",
        "age_70+": "Age: 70+ Years (vs 50-69)",
        "age_30-49": "Age: 30-49 Years (vs 50-69)",
        "age_<30": "Age: <30 Years (vs 50-69)",
        "gender_Male": "Gender: Male (vs Female)",
        "race_Missing": "Race: Missing (vs Caucasian)",
        "race_AfricanAmerican": "Race: African American (vs Caucasian)",
        "race_Hispanic": "Race: Hispanic (vs Caucasian)",
        "race_Asian": "Race: Asian (vs Caucasian)",
        "race_Other": "Race: Other (vs Caucasian)",
    }

    plot_df = or_df.copy()
    plot_df["label"] = plot_df["predictor"].map(lambda x: label_map.get(x, x))

    fig, ax = plt.subplots(figsize=(11, 8.2))
    y_pos = np.arange(len(plot_df))
    colors = [
        RED_ACCENT if (r["significant_0_05"] and r["adjusted_or"] > 1.0)
        else (TEAL if r["significant_0_05"] else SLATE)
        for _, r in plot_df.iterrows()
    ]

    ax.axvline(1.0, color=NAVY, linestyle="--", linewidth=1.4, label="Null Association (OR = 1.0)")
    for idx, (_, row) in enumerate(plot_df.iterrows()):
        c = colors[idx]
        ax.errorbar(
            row["adjusted_or"], idx,
            xerr=[[row["adjusted_or"] - row["ci_lower_95"]], [row["ci_upper_95"] - row["adjusted_or"]]],
            fmt="o", color=c, ecolor=c, elinewidth=1.8, capsize=3.5, markersize=6,
        )
        ax.text(
            row["ci_upper_95"] + 0.03, idx,
            f"{row['adjusted_or']:.2f} ({row['ci_lower_95']:.2f}-{row['ci_upper_95']:.2f})",
            va="center", fontsize=8, color=NAVY,
        )

    ax.set_yticks(y_pos)
    ax.set_yticklabels(plot_df["label"], fontsize=9)
    ax.set_xlabel("Adjusted Odds Ratio (95% Patient-Clustered CI)")
    ax.set_title(
        f"Multivariable Logistic Regression: Adjusted Odds Ratios for 30-Day Readmission\n"
        f"(n = {len(reg_df):,} encounters; {reg_df['patient_nbr'].nunique():,} patient clusters; associative, non-causal)"
    )
    ax.set_xlim(0.5, max(plot_df["ci_upper_95"]) * 1.25)
    plt.tight_layout()
    fig.savefig(visuals_dir / "odds_ratio_forest_plot.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    print(
        f"Statistical analysis complete: {len(stat_df)} hypothesis test rows, "
        f"{len(or_df)} regression predictors, forest plot saved."
    )
    return {
        "n_regression_encounters": int(len(reg_df)),
        "n_patient_clusters": int(reg_df["patient_nbr"].nunique()),
        "pseudo_r2": round(float(logit_res.prsquared), 4),
    }


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    run_statistical_analysis()
