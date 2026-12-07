# Real-World Evidence: Diabetes Patient Outcomes & Hospital Readmission Analysis

![Healthcare RWE Dashboard Preview](dashboard/dashboard_preview.png)

## Executive Summary

Unplanned 30-day hospital readmissions are a critical indicator of care-transition quality and healthcare resource strain. Using real-world electronic health record (EHR) encounter data from **130 US hospitals (1999–2008)**, this project investigates clinical, demographic, medication, and prior-utilization factors associated with 30-day hospital readmission among patients with diabetes.

- **Analytical Cohort:** **99,343 hospital encounters** across **69,990 unique patients** (after excluding 2,423 encounters ending in death or hospice transfer).
- **Observed 30-Day Readmission Rate:** **11.39%** at the encounter level (11,314 readmissions) and **12.58%** at the patient level (8,805 patients ever readmitted within 30 days).
- **Strongest Risk Factor:** Prior inpatient utilization—encounters with **2+ prior inpatient visits** had a **22.02%** 30-day readmission rate compared with **8.59%** for 0 prior visits (adjusted OR = **1.31** per additional visit, 95% CI: 1.29–1.32, *p* < 0.001).
- **Predictive Performance:** On a leakage-free, patient-grouped 80:20 test split (**19,802 encounters**, **0 overlapping patients**), a balanced Random Forest achieved **ROC-AUC = 0.6651** and **PR-AUC = 0.2121** (vs. 0.1119 baseline prevalence).

> **Scope & Disclaimer:** This is a retrospective observational real-world data (RWD) analysis conducted for educational and analytical portfolio purposes. All regression and machine learning findings represent **statistical associations and risk stratification**, not causal effects or a clinically validated decision system.

---

## Business Problem

Healthcare organizations must identify which discharged patients face elevated short-term readmission risk to target transitional care resources effectively. This analysis addresses eight core questions:

1. What proportion of hospital encounters result in readmission within 30 days?
2. Which patient cohorts exhibit higher observed readmission rates?
3. How is prior healthcare utilization (inpatient, emergency, outpatient) associated with 30-day readmission?
4. Is hospital length of stay (LOS) associated with readmission?
5. Are diabetes medication changes and insulin regimens associated with different readmission outcomes?
6. Which factors remain independently associated after multivariable adjustment?
7. Can an interpretable model stratify encounters with elevated readmission risk at discharge?
8. How should health systems prioritize further investigation and transitional-care pilots?

---

## Dataset Source & Citation

- **Source:** [UCI Machine Learning Repository — Diabetes 130-US Hospitals for Years 1999–2008 (Dataset #296)](https://archive.ics.uci.edu/dataset/296/diabetes-130-us-hospitals-for-years-1999-2008)
- **License:** Creative Commons Attribution 4.0 International (CC BY 4.0)
- **Raw Dimensions:** 101,766 encounters × 50 columns (71,518 unique patients)
- **Citation:** Strack, B., DeShazo, J. P., Gennings, C., Olmo, J. L., Ventura, S., Cios, K. J., & Clore, J. N. (2014). *Impact of HbA1c Measurement on Hospital Readmission Rates: Analysis of 70,000 Clinical Database Patient Records.* BioMed Research International, 2014, 781670.

---

## Technology Stack

- **Data & Statistical Computing:** Python 3.13, Pandas, NumPy, SciPy, Statsmodels
- **Database & Cohort Querying:** SQLite, SQL (CTEs, window functions, conditional aggregation)
- **Machine Learning:** Scikit-learn (`GroupShuffleSplit`, `ColumnTransformer`, `Pipeline`)
- **Visualization & BI:** Matplotlib, Seaborn, Tableau-ready CSV extracts
- **Consulting Deliverables:** ReportLab (PDF), Openpyxl (Excel), Python-pptx (PowerPoint), Jupyter Notebooks, Pytest

---

## Repository Structure

```text
healthcare-rwe-analytics/
├── run_pipeline.py                 # Single-command end-to-end pipeline
├── requirements.txt
├── INTERVIEW_GUIDE.md              # 20 Q&As, 60s/3m pitches, resume bullets
├── data/
│   ├── download_data.py            # Automated UCI download & schema verification
│   ├── data_dictionary.md          # Variable definitions & target caveats
│   ├── raw/                        # Raw UCI CSVs & metadata (git-ignored CSVs)
│   └── processed/                  # Cleaned CSV & SQLite DB (git-ignored)
├── src/
│   ├── data_cleaning.py            # Cohort exclusions, missingness, feature engineering
│   ├── database_setup.py           # Relational SQLite DB + SQL execution
│   ├── exploratory_analysis.py     # EDA metrics & 6 consulting-grade PNGs
│   ├── statistical_analysis.py     # Hypothesis tests + patient-clustered logit
│   ├── predictive_modelling.py     # Patient-grouped ML pipeline & subgroup checks
│   └── report_generation.py        # Tableau CSVs, dashboard preview, PDFs, XLSX, PPTX
├── sql/                            # 4 SQL scripts (10 analytical queries)
├── notebooks/                      # 4 executed Jupyter notebooks
├── dashboard/                      # Tableau extracts, preview PNG, setup guide
├── reports/                        # Executive PDF, Key Findings PDF, Excel, 5-slide PPTX
├── visuals/                        # 11 high-resolution PNG charts
├── outputs/                        # CSV/JSON analytical artifacts
└── tests/                          # Automated pytest QA suite
```

---

## Methodology

1. **Data Cleaning & Cohort Construction:** Preserved literal `"None"` in `A1Cresult` and `max_glu_serum` while treating `"?"` as missing. Dropped `weight` (96.86% missing). Excluded 2,423 encounters with expired or hospice discharge dispositions (`discharge_disposition_id` ∈ {11, 13, 14, 19, 20, 21}). Retained legitimate repeated encounters per patient.
2. **Target Definition:** Binary `readmitted_30d` (`1` = `<30`, `0` = `>30` or `NO`). Note that `NO` denotes no recorded readmission within the 130-hospital network, not confirmed absence of readmission elsewhere.
3. **SQL Relational Layer:** Normalized into `patients`, `encounters`, and 3 CMS lookup tables (`dim_admission_type`, `dim_discharge_disposition`, `dim_admission_source`).
4. **Statistical Analysis:** Predefined Chi-square and Mann–Whitney U tests with Holm–Bonferroni correction, replicated on index encounters (`n = 69,990`) as a patient-level sensitivity check, plus multivariable logistic regression with **patient-clustered standard errors**.
5. **Predictive Modelling:** 80:20 `GroupShuffleSplit` by `patient_nbr` (79,541 train / 19,802 test; **0 patient overlap**). Preprocessing fit exclusively on training data.

---

## Key Findings

### 1. Cohort & Utilization Patterns
- **Prior Inpatient Visits:** 30-day readmission rises sharply from **8.59%** (0 prior visits, *n* = 66,245) to **13.25%** (1 prior visit, *n* = 18,984) and **22.02%** (2+ prior visits, *n* = 14,114).
- **Length of Stay:** Readmitted encounters had a longer mean LOS (**4.77 vs. 4.33 days**; Mann–Whitney *p* = 6.18e-62, rank-biserial *r* = 0.0954).
- **Insulin & Medication Changes:** Unadjusted readmission rates were highest for decreased insulin (**14.22%**) and increased insulin (**13.33%**) vs. no insulin (**10.21%**). Crucially, general medication change (`change == 'Ch'`) was significant unadjusted (*p* = 5.14e-09) but **lost statistical significance after multivariable adjustment** (OR = **0.95**, 95% CI: 0.90–1.00, *p* = 0.055), demonstrating confounding by clinical complexity.

### 2. Multivariable Logistic Regression (Patient-Clustered SEs, *n* = 99,340)
- **Discharge to Short-Term Hospital:** Adjusted OR = **1.83** (95% CI: 1.62–2.06, *p* < 0.001) vs. Home
- **Discharge to Post-Acute / SNF / Rehab:** Adjusted OR = **1.71** (95% CI: 1.62–1.81, *p* < 0.001) vs. Home
- **Left Against Medical Advice (AMA):** Adjusted OR = **1.44** (95% CI: 1.14–1.82, *p* = 0.002) vs. Home
- **Insulin Decreased (vs. No Insulin):** Adjusted OR = **1.31** (95% CI: 1.21–1.42, *p* < 0.001)
- **Prior Inpatient Visits (per +1 visit):** Adjusted OR = **1.31** (95% CI: 1.29–1.32, *p* < 0.001)
- **HbA1c Measured (vs. Not Measured):** Adjusted OR = **0.90** (95% CI: 0.85–0.95, *p* < 0.001)

---

## Model Performance (Patient-Grouped Test Set, *n* = 19,802)

| Model | ROC-AUC | PR-AUC | Recall | Specificity | Precision | F1-Score | Accuracy | Brier Score |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Dummy Classifier (Baseline)** | 0.5000 | 0.1119 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | 0.8881 | 0.1119 |
| **Logistic Regression (Balanced)** | 0.6560 | 0.2034 | 0.5469 | 0.6729 | 0.1740 | 0.2641 | 0.6588 | 0.2290 |
| **Random Forest (Balanced)** | **0.6651** | **0.2121** | **0.6051** | 0.6430 | **0.1760** | **0.2727** | 0.6387 | 0.2195 |

> **Why Accuracy Is Misleading:** Because only **11.19%** of test encounters are 30-day readmissions, a trivial majority-class classifier achieves **88.81% accuracy** while catching **0%** of readmissions. ROC-AUC, PR-AUC, and Recall/Specificity trade-offs are far more informative.

---

## Visualizations

| Healthcare Utilization | Adjusted Odds Ratios | ROC Curve |
| :---: | :---: | :---: |
| ![Healthcare Utilization](visuals/healthcare_utilization.png) | ![Odds Ratio Forest Plot](visuals/odds_ratio_forest_plot.png) | ![ROC Curve](visuals/roc_curve.png) |

---

## Business Recommendations

1. **Prioritize Post-Discharge Follow-Up Investigations for High-Utilization Patients**
   - *Observed Evidence:* Patients with 2+ prior inpatient visits exhibit a 22.02% 30-day readmission rate (2.56× the 0-visit group).
   - *Business Interpretation:* Prior acute utilization is a strong marker of clinical frailty or care fragmentation.
   - *Proposed Intervention:* Pilot structured 48–72 hour post-discharge nurse/care-coordinator outreach for patients with 2+ prior inpatient admissions.
   - *Validation Required:* Prospective A/B or stepped-wedge pilot to measure causal impact on readmissions and net cost.

2. **Audit Post-Acute & Inter-Facility Care Transitions**
   - *Observed Evidence:* Transfers to short-term hospitals (OR = 1.83) and SNF/rehab facilities (OR = 1.71) carry the highest adjusted readmission odds.
   - *Business Interpretation:* Handoffs across care settings are vulnerable to discharge summary delays and medication discrepancies.
   - *Proposed Intervention:* Investigate standardized warm-handoff checklists and shared EHR discharge summaries with partner SNFs.
   - *Validation Required:* Root-cause chart review of SNF-discharged readmissions to separate unavoidable clinical progression from preventable gaps.

3. **Target Medication Reconciliation Audits for Insulin Titration Encounters**
   - *Observed Evidence:* Encounters with insulin dose adjustments (Down: 14.22%, Up: 13.33%) have elevated unadjusted and adjusted readmission odds (OR = 1.20–1.31).
   - *Business Interpretation:* Active insulin titration during hospitalization signals glycemic instability and higher post-discharge hypoglycemia/hyperglycemia risk.
   - *Proposed Intervention:* Prioritize pharmacist-led discharge medication reconciliation and teach-back education for insulin-adjusted patients.
   - *Validation Required:* Prospective evaluation using contemporary outpatient glycemic and adherence data.

---

## Study Limitations

- **Observational Design:** Cannot establish causation; associations such as insulin titration or HbA1c measurement are subject to confounding by indication.
- **Historical Data (1999–2008):** Predates modern diabetes therapies (e.g., SGLT2 inhibitors, GLP-1 receptor agonists), contemporary EHRs, and CMS Hospital Readmissions Reduction Program (HRRP) incentives.
- **Missing Clinical & Social Variables:** Lacks lab values (eGFR, continuous HbA1c), vital signs, outpatient medication adherence, and social determinants of health.
- **Network-Bounded Outcome:** `NO` indicates no recorded readmission within the 130 participating hospitals, not confirmed absence of readmission elsewhere.
- **Moderate Predictive Discrimination:** ROC-AUC of 0.6651 reflects the ceiling of administrative/discharge-level EHR features and is not clinically deployable without richer clinical data and external validation.

---

## Reproduction Instructions

```bash
# 1. Clone repository and enter directory
cd healthcare-rwe-analytics

# 2. Create virtual environment and install dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 3. Run the complete automated pipeline (download -> clean -> SQL -> EDA -> stats -> ML -> reports)
python run_pipeline.py

# 4. Run automated quality assurance tests
pytest tests/test_pipeline.py -v
```

---

## License

This project's code and documentation are released under the [MIT License](LICENSE). The underlying dataset is provided by the UCI Machine Learning Repository under CC BY 4.0.
