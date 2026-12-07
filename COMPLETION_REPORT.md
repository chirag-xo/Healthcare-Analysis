# Project Completion Report — `healthcare-rwe-analytics`

## 1. Executive Summary & Cohort Metrics
- **Raw Dataset Dimensions:** `101,766` hospital encounters × `50` columns (`71,518` unique patients), sourced from the UCI Machine Learning Repository (`Diabetes 130-US Hospitals for Years 1999–2008`).
- **Exclusions:** `2,423` encounters with expired or hospice discharge dispositions (`discharge_disposition_id` ∈ `{11, 13, 14, 19, 20, 21}`) where 30-day readmission is not observable.
- **Final Analytical Cohort:** **`99,343` encounters** across **`69,990` unique patients**.
- **Actual 30-Day Readmission Rate:** **`11.39%`** at the encounter level (`11,314` readmissions) and **`12.58%`** at the patient level (`8,805` patients ever readmitted within 30 days).

## 2. Top Statistically Supported Findings
- **Prior Inpatient Utilization:** 30-day readmission rises from **8.59%** (`0` prior visits, *n* = 66,245) to **13.25%** (`1` prior visit, *n* = 18,984) and **22.02%** (`2+` prior visits, *n* = 14,114). In patient-clustered multivariable logistic regression, each additional prior inpatient visit is associated with **OR = 1.31** (95% CI: 1.29–1.32, *p* < 0.001).
- **Discharge Destination:** Relative to routine home discharge, transfers to short-term hospitals (**OR = 1.83**, 95% CI: 1.62–2.06), Post-Acute/SNF/Rehab (**OR = 1.71**, 95% CI: 1.62–1.81), and Left AMA (**OR = 1.44**, 95% CI: 1.14–1.82) carry significantly higher adjusted odds.
- **Insulin & Medication Confounding:** Unadjusted 30-day readmission rates are higher for insulin Down (**14.22%**) and Up (**13.33%**) vs. No insulin (**10.21%**). General medication change (`med_change`) is significant unadjusted (*p* = 5.14e-09) but **non-significant after multivariable adjustment** (OR = 0.95, 95% CI: 0.90–1.00, *p* = 0.055), demonstrating confounding by clinical complexity.
- **Length of Stay & Sensitivity Checks:** Readmitted encounters have longer mean LOS (**4.77 vs. 4.33 days**, Mann–Whitney *p* = 6.18e-62, rank-biserial *r* = 0.0954). All 5 hypothesis tests remain significant after Holm–Bonferroni correction and in the patient-level index-encounter sensitivity analysis (`n = 69,990`).

## 3. Model Evaluation Results (Patient-Grouped Test Set, *n* = 19,802; 0 Overlapping Patients)
| Model | ROC-AUC | PR-AUC | Recall | Specificity | Precision | F1 | Accuracy | Brier |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Dummy Classifier (Baseline) | 0.5000 | 0.1119 | 0.0000 | 1.0000 | 0.0000 | 0.0000 | 0.8881 | 0.1119 |
| Logistic Regression (Balanced) | 0.6560 | 0.2034 | 0.5469 | 0.6729 | 0.1740 | 0.2641 | 0.6588 | 0.2290 |
| **Random Forest (Balanced)** | **0.6651** | **0.2121** | **0.6051** | 0.6430 | **0.1760** | **0.2727** | 0.6387 | 0.2195 |

## 4. Deliverables & Verification
- **Pipeline:** `run_pipeline.py` (executes end-to-end in ~7.5 seconds).
- **SQLite & SQL:** 4 SQL scripts (`sql/*.sql`), 10 executed queries saved to `outputs/sql_*.csv`.
- **Notebooks:** 4 executed Jupyter notebooks (`notebooks/01_data_cleaning.ipynb` through `04_predictive_modelling.ipynb`).
- **Dashboard:** `dashboard/tableau_data.csv`, `dashboard/cohort_summary.csv`, `dashboard/dashboard_preview.png`, `dashboard/tableau_setup_guide.md`.
- **Reports:** `reports/executive_summary.pdf`, `reports/key_findings.pdf`, `reports/healthcare_analysis.xlsx` (8 tabs), `reports/executive_presentation.pptx` (5 slides).
- **Visualizations:** 11 high-resolution PNG charts in `visuals/`.
- **Automated Tests:** `pytest tests/test_pipeline.py -v` — **4/4 passed**.

## 5. Remaining Manual Steps & Known Limitations
- **Tableau Workbook:** Use `dashboard/tableau_setup_guide.md` to import `tableau_data.csv` and `cohort_summary.csv` into Tableau Desktop/Public if an interactive `.twbx` is needed.
- **Limitations:** Historical 1999–2008 observational data, unmeasured clinical/social confounders (eGFR, continuous HbA1c, adherence), network-bounded readmission capture, and moderate predictive discrimination (0.6651 AUC)—not a clinically validated decision tool.
