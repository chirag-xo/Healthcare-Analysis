# Interview Preparation & Resume Guide

## Resume Entry

**Real-World Evidence: Diabetes Patient Outcomes & Hospital Readmission Analysis**
*Tech Stack:* Python (Pandas, Statsmodels, Scikit-learn, SciPy, Matplotlib), SQL (SQLite), Tableau-ready Extracts, ReportLab, Openpyxl, Python-pptx

- **Analyzed 99,343 inpatient diabetes encounters** (69,990 unique patients across 130 US hospitals) by building an end-to-end Python/SQLite RWE pipeline, excluding 2,423 expired/hospice discharges and engineering utilization, ICD-9 diagnosis, and medication features.
- **Quantified independent readmission risk factors** via Holm-Bonferroni corrected hypothesis tests and patient-clustered multivariable logistic regression, identifying prior inpatient visits (OR = 1.31 per visit, *p* < 0.001; 22.02% vs. 8.59% rate) and post-acute/SNF transfers (OR = 1.71) as primary risk drivers while exposing medication-change confounding (*p* = 0.055 adjusted).
- **Developed a leakage-free, patient-grouped predictive pipeline** (`GroupShuffleSplit`, 0 overlapping patients) achieving **0.6651 ROC-AUC** and **0.2121 PR-AUC** (1.90× baseline), and delivered executive PDFs, an 8-tab Excel workbook, a 5-slide consulting deck, and Tableau-ready datasets.

---

## 60-Second Project Explanation

> "I built an end-to-end real-world evidence analytics project using the UCI Diabetes 130-US Hospitals dataset—101,766 inpatient encounters across 130 hospitals. After excluding 2,423 expired and hospice discharges where 30-day readmission isn't observable, I analyzed 99,343 encounters across 69,990 patients in SQLite and Python.
>
> The overall 30-day readmission rate was 11.39%. Using patient-clustered multivariable logistic regression, I found that prior inpatient utilization was the strongest driver—patients with 2+ prior inpatient visits had a 22.02% readmission rate versus 8.59% for those with none—and discharge to post-acute/SNF facilities carried 1.71× higher adjusted odds. Interestingly, general medication change looked significant unadjusted, but lost significance after adjusting for clinical complexity, showing classic confounding.
>
> For prediction at discharge, I used a patient-grouped 80:20 split so no patient appeared in both train and test sets, achieving 0.665 ROC-AUC with Random Forest, and packaged the findings into executive PDFs, an Excel workbook, a 5-slide deck, and Tableau-ready extracts."

---

## 3-Minute Detailed Interview Walkthrough

1. **Business Context & Cohort Design (45s):** Explain the clinical and operational cost of unplanned 30-day readmissions, why we excluded 2,423 expired/hospice encounters (competing risk / unobservable outcome), and why we retained repeated encounters per patient while preserving `"None"` in `A1Cresult` and `max_glu_serum`.
2. **SQL & Exploratory Insights (45s):** Walk through the normalized SQLite schema (`patients`, `encounters`, 3 CMS lookup tables) and highlight the 2.56× readmission gradient by prior inpatient visits (8.59% → 13.25% → 22.02%) and insulin titration patterns (Down: 14.22%, Up: 13.33% vs. No: 10.21%).
3. **Statistical Rigor & Confounding (45s):** Explain the 5 predefined hypothesis tests with Holm–Bonferroni correction, the patient-level index-encounter sensitivity check (`n = 69,990`), and the patient-clustered logistic regression—emphasizing how `med_change` dropped from *p* = 5.14e-09 unadjusted to *p* = 0.0552 adjusted.
4. **Leakage-Free Modelling & Consulting Recommendations (45s):** Contrast the misleading 88.81% accuracy of the Dummy Classifier against Logistic Regression (0.6560 AUC) and Random Forest (0.6651 AUC, 60.51% recall). Close with targeted transitional-care pilot recommendations and explicit study limitations (1999–2008 observational data, network-bounded outcomes).

---

## 20 Likely Interview Questions & Concise Answers

1. **Why did you select this dataset?**
   It is a benchmark multi-center EHR dataset (101,766 encounters, 130 US hospitals) with rich demographic, utilization, ICD-9 diagnosis, and medication data ideal for demonstrating RWE cohort construction, confounding analysis, and patient-grouped ML.
2. **How did you define the business problem?**
   Identify patient, utilization, and treatment factors associated with 30-day readmission at hospital discharge, and evaluate whether an interpretable model can stratify elevated-risk encounters for targeted transitional-care investigation.
3. **Why did you exclude 2,423 encounters?**
   Those encounters had `discharge_disposition_id` in `{11, 13, 14, 19, 20, 21}` (expired or hospice). Patients who die or enter hospice cannot be meaningfully readmitted to acute care, so keeping them in the denominator (`readmitted_30d = 0`) would bias readmission rates downward.
4. **Why didn't you drop repeated encounters from the same patient?**
   Dropping repeated encounters discards real-world utilization history and shrinks the sample. Instead, we retained all 99,343 encounters, used patient-clustered standard errors in regression, ran a 1-encounter-per-patient sensitivity analysis (`n = 69,990`), and grouped by `patient_nbr` in ML splitting.
5. **What subtle data-cleaning bug did you catch in `A1Cresult` and `max_glu_serum`?**
   Pandas' default `read_csv` converts the literal string `"None"` (meaning lab test not ordered) into `NaN`. Passing `keep_default_na=False, na_values=["?", ""]` preserved `"None"` as a valid clinical category while still parsing `"?"` as missing.
6. **What does `readmitted = "NO"` actually mean?**
   It means no readmission was recorded within the 130 participating hospitals during the study window—not confirmed absence of readmission at an outside hospital or post-study death.
7. **How did you structure the SQLite database?**
   A star-like relational schema with `patients` (patient-level aggregates), `encounters` (encounter-level clinical/target variables), and 3 lookup tables (`dim_admission_type`, `dim_discharge_disposition`, `dim_admission_source`) parsed from `IDS_mapping.csv`.
8. **How did your SQL queries prevent misleading cohort rankings?**
   We distinguished encounter-level (11.39%) from patient-level (12.58%) rates, used `NULLIF(..., 0)` for safe division, and enforced `HAVING COUNT(*) >= 200` in multi-dimensional segmentation so tiny noisy cohorts wouldn't top the ranking.
9. **Why did you run both Chi-square and Mann–Whitney U tests?**
   Categorical predictors (`age_group`, `prior_inpatient_cat`, `med_change`, `insulin_status`) require Chi-square tests of independence with Cramér's V effect size, whereas `los_days` is right-skewed count data, making non-parametric Mann–Whitney U (with rank-biserial *r*) more appropriate than assuming normality.
10. **Why apply Holm–Bonferroni correction?**
    Testing 5 hypotheses simultaneously inflates family-wise Type I error. Holm–Bonferroni controls the family-wise error rate while being less conservative than standard Bonferroni.
11. **Why use patient-clustered standard errors in logistic regression?**
    Standard errors assume independent observations. Repeated encounters from the same patient are positively correlated; clustering by `patient_nbr` adjusts the variance-covariance matrix so confidence intervals and *p*-values aren't artificially narrow.
12. **How do you interpret an Adjusted Odds Ratio of 1.31 for prior inpatient visits?**
    Holding the other measured covariates constant, each additional prior inpatient visit is associated with 31% higher *odds* of 30-day readmission. It is not a 31% increase in probability, and it does not prove causation.
13. **What was the most interesting confounding finding?**
    General medication change (`med_change`) was highly significant unadjusted (*p* = 5.14e-09), but became non-significant after multivariable adjustment (OR = 0.95, *p* = 0.0552), because medication changes co-occur with insulin titration and higher clinical complexity.
14. **Why use `GroupShuffleSplit` by `patient_nbr`?**
    A random row-level split would place different encounters of the same patient in both train and test sets, allowing the model to memorize patient-specific patterns and inflating test AUC. `GroupShuffleSplit` guarantees 0 patient overlap.
15. **What other data leakage risks did you prevent?**
    We excluded `encounter_id`, `patient_nbr`, `readmitted`, `readmitted_any`, `encounter_seq`, and `patient_total_encounters` (which encodes future encounters), and fit all imputers, scalers, and encoders strictly on `X_train`.
16. **Why is 88.81% accuracy misleading here?**
    With 11.19% positive prevalence in the test set, a Dummy Classifier predicting `0` for every encounter achieves 88.81% accuracy but 0% recall—it misses every single readmitted patient.
17. **Why choose Logistic Regression and Random Forest over deep learning?**
    For tabular EHR data with ~20–30 clinical/administrative features, Logistic Regression provides transparent odds ratios and Random Forest captures non-linear interactions with minimal tuning, whereas deep learning adds complexity without meaningful gain here.
18. **How did you evaluate calibration and subgroup performance?**
    We computed Brier scores and quantile calibration curves, and evaluated ROC-AUC across `age_cohort`, `gender`, and `race` subgroups (`n >= 200`) on the held-out test set to check for performance disparities.
19. **How would you translate these findings into a healthcare consulting recommendation?**
    Recommend targeted *pilot investigations*—such as 48–72 hour post-discharge outreach for 2+ prior inpatient patients and warm handoffs for SNF transfers—while explicitly stating that prospective A/B or stepped-wedge testing is needed to prove causal readmission reduction.
20. **What are the biggest limitations of this study?**
    Historical 1999–2008 data (predating SGLT2i/GLP-1 therapies), observational design with unmeasured confounders (eGFR, social determinants), network-bounded readmission capture, and moderate discrimination (0.6651 AUC) unsuitable for standalone clinical deployment.
